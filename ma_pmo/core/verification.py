# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""One verification report per run (roadmap 15, step 1; docs/VERIFY-EVAL.md).

What the checks a run went through found, in one place: how each step ended, whether every item
its messages cite exists, what the guardrails found and under which policy version, the
tolerance exceptions it raised, what the commit gate committed and held, and the decision records
it left. Each part lists what needs attention; a part with nothing listed is clean.

    GET /runs/{id}/verification[?format=md]
    ma-pmo verify RUN

Reading a report changes nothing. The tracker is read when the report is made.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from sqlalchemy import select

from ma_pmo.core import fingerprint, runs
from ma_pmo.core.times import iso
from ma_pmo.db.models import AgentMessageRow, Approval, DecisionRecord, GuardrailCheck, KnowledgeDoc
from ma_pmo.db.session import get_session

FORMAT = "ma-pmo-verification/1"
PARTS = ("steps", "evidence", "policy", "tolerances", "review", "decisions", "consistency")
BAD = (runs.FAILED, runs.INTERRUPTED, runs.CANCELLED)  # a step or run that ended this way
TRACKER_NOTE = ("Tracker fields are checked against the projects as the tracker returns them "
                "now, which can differ from the run's time.")


def _steps(run: dict[str, Any]) -> dict[str, Any]:
    steps = [{"seq": s["seq"], "agent": s["agent"], "status": s["status"],
              "attempts": s["attempts"], "error": s["error"]} for s in run["steps"]]
    attention = [f"step {s['seq']} ({s['agent']}) {s['status']}"
                 + (f": {s['error']}" if s["error"] else "")
                 for s in steps if s["status"] in BAD]
    if run["status"] in BAD:
        attention.insert(0, f"run {run['status']}" + (f": {run['error']}" if run["error"] else ""))
    from ma_pmo.core import recovery

    recovered = [{"record": r["id"], "title": r["title"],
                  "undone": sum(1 for c in r.get("consequences") or [] if c.get("undone"))}
                 for r in recovery.recovered(run["run_id"])]
    return {"run_status": run["status"], "steps": steps, "recovered": recovered,
            "attention": attention}


def _fields(sender: str, scope: str, cache: dict[tuple[str, str], dict[str, dict]]
            ) -> dict[str, dict]:
    """The projects as the tracker the sending agent reads returns them now."""
    if (sender, scope) not in cache:
        from ma_pmo.agents import registry as agents
        from ma_pmo.integrations.registry import get_tracker

        try:
            tracker = getattr(agents._instances.get(sender), "tracker", None) or get_tracker()
            status = tracker.get_portfolio_status(scope)
        except Exception:  # noqa: BLE001  (a tracker that cannot answer: no field is found)
            status = None
        cache[(sender, scope)] = ({p["project_id"]: p for p in status.get("projects", [])}
                                  if status else {})
    return cache[(sender, scope)]


def _evidence(rows: list[dict[str, Any]], workflow_steps: set[str]) -> dict[str, Any]:
    with get_session() as s:
        cited_ids = {ev.get("ref") for r in rows for ev in r["evidence"]
                     if ev.get("kind") == "message"}
        known = set(s.scalars(select(AgentMessageRow.message_id).where(
            AgentMessageRow.message_id.in_(cited_ids)))) if cited_ids else set()
        lesson_ids = {ev.get("ref") for r in rows for ev in r["evidence"]
                      if ev.get("kind") == "knowledge"}
        lessons = set(s.scalars(select(KnowledgeDoc.id).where(
            KnowledgeDoc.id.in_(lesson_ids)))) if lesson_ids else set()
    trackers: dict[tuple[str, str], dict[str, dict]] = {}
    by_kind: Counter[str] = Counter()
    found_by_kind: Counter[str] = Counter()
    missing = []
    for r in rows:
        for ev in r["evidence"]:
            kind, ref, field = ev.get("kind"), ev.get("ref"), ev.get("field")
            if kind == "message":
                ok = ref in known
            elif kind == "knowledge":
                ok = ref in lessons
            elif kind == "step":
                ok = ref in workflow_steps
            elif kind == "tracker":
                scope = (r["task_ref"] or "").split("/")[0]
                project = _fields(r["sender"], scope, trackers).get(ref) or {}
                ok = bool(field) and field in project
            else:
                continue
            by_kind[kind] += 1
            found_by_kind[kind] += ok
            if not ok:
                missing.append({"message_id": r["message_id"], "sender": r["sender"], "kind": kind,
                                "ref": ref, "field": field})
    return {"messages": len(rows), "cited": sum(by_kind.values()),
            "found": sum(found_by_kind.values()),
            "by_kind": {k: {"cited": by_kind[k], "found": found_by_kind[k]} for k in by_kind},
            "missing": missing, "note": TRACKER_NOTE,
            "attention": [f"{m['sender']} cites {m['kind']} {m['ref']}"
                          + (f".{m['field']}" if m["field"] else "") + ", not found"
                          for m in missing]}


def _policy(run_id: str) -> dict[str, Any]:
    from ma_pmo.core import guardrails

    with get_session() as s:
        checks = s.scalars(select(GuardrailCheck).where(GuardrailCheck.run_id == run_id)
                           .order_by(GuardrailCheck.id)).all()
        counted = Counter((c.name, c.mode, c.outcome, c.decision) for c in checks)
        found = [guardrails.as_dict(c) for c in checks if c.outcome != guardrails.ALLOW]
        versions = sorted({c.policy_version for c in checks})
    return {"results": len(checks), "policy_versions": versions,
            "counts": [{"guardrail": n, "mode": m, "outcome": o, "decision": d, "count": k}
                       for (n, m, o, d), k in sorted(counted.items())],
            "found": found,
            "attention": [f"{f['name']} ({f['mode']}) found {f['outcome']}, took effect: "
                          f"{f['decision']}" + (f": {f['reason']}" if f.get("reason") else "")
                          for f in found]}


def _tolerances(run_id: str) -> dict[str, Any]:
    with get_session() as s:
        rows = s.scalars(select(Approval).where(Approval.run_id == run_id)
                         .order_by(Approval.id)).all()
        exceptions = [{"approval_id": a.id, "decision": a.decision, "approver": a.approver,
                       "breaches": (a.reason or {}).get("breaches", [])}
                      for a in rows if (a.reason or {}).get("kind") == "exception"]
    return {"exceptions": exceptions,
            "attention": [f"approval {e['approval_id']} ({e['decision']}): "
                          + "; ".join(f"{b.get('project')} {b.get('dimension')} "
                                      f"{b.get('forecast')} past {b.get('tolerance')}"
                                      for b in e["breaches"]) for e in exceptions]}


def _review(state: dict[str, Any]) -> dict[str, Any]:
    outcome = state.get("commit")
    if outcome is None:
        return {"gate": False, "attention": []}
    return {"gate": True, "decisions": len(outcome),
            "committed": sum(o["status"] == "committed" for o in outcome),
            "held": [{"message_id": o["message_id"], "schema": o["schema"],
                      "project_id": o.get("project_id"), "challenges": len(o["challenges"]),
                      "alternatives": len(o.get("alternatives", [])), "missing": o["missing"]}
                     for o in outcome if o["status"] != "committed"],
            "attention": []}


def _decisions(run_id: str) -> dict[str, Any]:
    with get_session() as s:
        rows = s.scalars(select(DecisionRecord).where(DecisionRecord.run_id == run_id)
                         .order_by(DecisionRecord.created_at)).all()
        records = [{"id": r.id, "kind": r.kind, "title": r.title, "status": r.status}
                   for r in rows]
    return {"records": records, "by_status": dict(Counter(r["status"] for r in records)),
            "attention": []}


def build(run_id: str) -> dict[str, Any] | None:
    """The report for one run of this workspace, or None if there is no such run."""
    run = runs.get_run(run_id)
    if run is None:
        return None
    state = runs.get_state(run_id)
    workflow_steps = {st.get("id") for st in (state.get("spec") or {}).get("steps", [])
                      if st.get("id")}
    with get_session() as s:
        rows = [{"message_id": m.message_id, "sender": m.sender, "task_ref": m.task_ref,
                 "evidence": m.evidence or []}
                for m in s.scalars(select(AgentMessageRow).where(
                    AgentMessageRow.run_id == run_id, runs.live(AgentMessageRow.dedupe_key))
                                   .order_by(AgentMessageRow.timestamp))]
    parts = {"steps": _steps(run), "evidence": _evidence(rows, workflow_steps),
             "policy": _policy(run_id), "tolerances": _tolerances(run_id),
             "review": _review(state), "decisions": _decisions(run_id),
             "consistency": fingerprint.earlier(run_id)}
    return {"format": FORMAT, "generated_at": iso(datetime.now()),
            "run": {k: run[k] for k in ("run_id", "kind", "workflow", "scope", "status",
                                        "workflow_version", "started_at", "finished_at")},
            "clean": all(not p["attention"] for p in parts.values()),
            "attention": {name: p["attention"] for name, p in parts.items() if p["attention"]},
            **parts}


def summary(report: dict[str, Any]) -> dict[str, Any]:
    """One line of a report, for the evidence pack."""
    ev = report["evidence"]
    return {"run_id": report["run"]["run_id"], "workflow": report["run"]["workflow"],
            "status": report["run"]["status"], "clean": report["clean"],
            "evidence": f"{ev['found']}/{ev['cited']}",
            "guardrail_findings": len(report["policy"]["found"]),
            "exceptions": len(report["tolerances"]["exceptions"]),
            "held": len(report["review"].get("held", [])),
            "attention": sorted(report["attention"])}


def for_period(start: datetime, end: datetime) -> list[dict[str, Any]]:
    """Summaries of every run of this workspace started in [start, end)."""
    from ma_pmo.db.models import Run

    with get_session() as s:
        ids = list(s.scalars(select(Run.id).where(Run.started_at >= start, Run.started_at < end)
                             .order_by(Run.started_at)))
    return [summary(r) for r in (build(i) for i in ids) if r is not None]


def _n(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def to_markdown(r: dict[str, Any]) -> str:
    run = r["run"]
    lines = [f"# Verification: run {run['run_id']}", "",
             f"{run['kind']} `{run['workflow']}` on {run['scope']}, {run['status']}, "
             f"{run['started_at']} to {run['finished_at'] or '-'}.", "",
             "**Clean: nothing needs attention.**" if r["clean"] else
             "**Needs attention:** " + ", ".join(r["attention"]) + ".", ""]

    def attention(part: dict[str, Any]) -> list[str]:
        return [f"- {a}" for a in part["attention"]] or ["- nothing needs attention"]

    st = r["steps"]
    lines += ["## Steps", ""] + [f"- {s['seq']} {s['agent']}: {s['status']}"
                                 + (f" after {s['attempts']} attempts" if s["attempts"] > 1 else "")
                                 for s in st["steps"]]
    lines += [f"- recovered: {x['title']}; {_n(x['undone'], 'item')} undone ({x['record']})"
              for x in st.get("recovered") or []]
    lines += [""] + attention(st)
    ev = r["evidence"]
    lines += ["", "## Evidence", "",
              f"{ev['messages']} messages cite {ev['cited']} items; {ev['found']} found.", "",
              "| kind | cited | found |", "|---|---:|---:|"]
    lines += [f"| {k} | {v['cited']} | {v['found']} |" for k, v in ev["by_kind"].items()]
    lines += ["", f"_{ev['note']}_", ""] + attention(ev)
    po = r["policy"]
    lines += ["", "## Policy", "",
              f"{po['results']} guardrail results under policy version"
              f"{'s' if len(po['policy_versions']) > 1 else ''} "
              f"{', '.join(map(str, po['policy_versions'])) or '-'}.", ""]
    if po["counts"]:
        lines += ["| guardrail | mode | found | took effect | count |", "|---|---|---|---|---:|"]
        lines += [f"| {c['guardrail']} | {c['mode']} | {c['outcome']} | {c['decision']} | "
                  f"{c['count']} |" for c in po["counts"]] + [""]
    lines += attention(po)
    lines += ["", "## Tolerances", ""] + attention(r["tolerances"])
    rv = r["review"]
    lines += ["", "## Review", ""]
    if not rv["gate"]:
        lines.append("No commit gate in this run.")
    else:
        lines.append(f"{rv['decisions']} decisions at the commit gate: {rv['committed']} "
                     f"committed, {len(rv['held'])} held for a person.")
        lines += [f"- held: {h['schema']} {h['project_id'] or ''} "
                  f"({_n(h['challenges'], 'challenge')}, {_n(h['alternatives'], 'alternative')}"
                  + (f", not checked: {', '.join(h['missing'])}" if h["missing"] else "") + ")"
                  for h in rv["held"]]
    de = r["decisions"]
    lines += ["", "## Decision records", ""]
    lines += [f"- {d['id']} {d['kind']} {d['status']}: {d['title']}" for d in de["records"]] \
        or ["- none"]
    co = r.get("consistency") or {}
    lines += ["", "## Consistency", ""]
    if not co.get("fingerprinted"):
        lines.append("This run has no fingerprints (it is not a scenario run, or it is older).")
    else:
        lines.append(f"Input `{co['input'][:12]}`, output `{co['output'][:12]}`, "
                     f"{_n(co['llm_calls'], 'LLM call')}.")
        lines += [f"- run {e['run_id']}: same input, "
                  + ("same output" if e["same_output"] else "different output")
                  + ("" if e["deterministic"] else " (an LLM was called)")
                  for e in co["earlier"]] or ["- no earlier run with the same input"]
        lines += [""] + [f"- {a}" for a in co["attention"]]
    return "\n".join(lines) + "\n"
