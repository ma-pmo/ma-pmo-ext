# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The verification report's evaluation (roadmap 15, step 1; docs/VERIFY-EVAL.md).

    ma-pmo eval --verify

Every built-in scenario and every review case runs in a throwaway workspace on the deterministic
path; inside it, the report of each run is compared with counts taken straight from the tables,
the evidence pack is checked for a line per run, and table rows are counted before and after.
Then six faults written for this step are planted, one at a time, after each built-in scenario,
and the report is read before and after.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select, update

from ma_pmo.core import runs, verification
from ma_pmo.db.models import (
    AgentMessageRow,
    Approval,
    DecisionRecord,
    GuardrailCheck,
    KnowledgeDoc,
    Run,
    RunStep,
)
from ma_pmo.db.session import get_session

MARK = "planted"
FAULTS: dict[str, str] = {  # fault -> the part that should name it
    "missing_message": "evidence", "missing_lesson": "evidence", "missing_field": "evidence",
    "guardrail_blocked": "policy", "guardrail_observed": "policy", "step_failed": "steps",
}
COUNTS = ("runs", "reports", "agree", "rows_changed", "packs", "packs_complete")


# ---- counts straight from the tables ----------------------------------------------------------

def _tracked(sender: str, scope: str) -> dict[str, dict]:
    from ma_pmo.agents import registry as agents
    from ma_pmo.integrations.registry import get_tracker

    tracker = getattr(agents._instances.get(sender), "tracker", None) or get_tracker()
    return {p["project_id"]: p for p in tracker.get_portfolio_status(scope).get("projects", [])}


def direct(run_id: str) -> dict[str, int]:
    """What the report should say, counted from the tables, as the records evaluation counts."""
    spec = runs.get_state(run_id).get("spec") or {}
    steps = {s.get("id") for s in spec.get("steps", [])}
    with get_session() as s:
        ids = set(s.scalars(select(AgentMessageRow.message_id)))
        lessons = set(s.scalars(select(KnowledgeDoc.id)))
        rows = [(m.sender, m.task_ref or "", m.evidence or []) for m in s.scalars(
            select(AgentMessageRow).where(AgentMessageRow.run_id == run_id))]
        checks = s.scalar(select(func.count()).select_from(GuardrailCheck).where(
            GuardrailCheck.run_id == run_id)) or 0
        exceptions = sum(1 for a in s.scalars(select(Approval).where(Approval.run_id == run_id))
                         if (a.reason or {}).get("kind") == "exception")
        records = s.scalar(select(func.count()).select_from(DecisionRecord).where(
            DecisionRecord.run_id == run_id)) or 0
    cited = found = 0
    trackers: dict[tuple[str, str], dict[str, dict]] = {}
    for sender, task_ref, evidence in rows:
        for ev in evidence:
            kind, ref, field = ev.get("kind"), ev.get("ref"), ev.get("field")
            if kind == "message":
                ok = ref in ids
            elif kind == "knowledge":
                ok = ref in lessons
            elif kind == "step":
                ok = ref in steps
            elif kind == "tracker":
                key = (sender, task_ref.split("/")[0])
                if key not in trackers:
                    trackers[key] = _tracked(*key)
                ok = bool(field) and field in (trackers[key].get(ref) or {})
            else:
                continue
            cited += 1
            found += ok
    outcome = runs.get_state(run_id).get("commit") or []
    return {"cited": cited, "found": found, "guardrails": checks,
            "held": sum(o["status"] != "committed" for o in outcome),
            "exceptions": exceptions, "records": records}


def said(report: dict[str, Any]) -> dict[str, int]:
    return {"cited": report["evidence"]["cited"], "found": report["evidence"]["found"],
            "guardrails": report["policy"]["results"],
            "held": len(report["review"].get("held", [])),
            "exceptions": len(report["tolerances"]["exceptions"]),
            "records": len(report["decisions"]["records"])}


def _rows() -> dict[str, int]:
    from ma_pmo.db.models import Base

    with get_session() as s:
        return {t.name: s.scalar(select(func.count()).select_from(t)) or 0
                for t in Base.metadata.sorted_tables}


def inspect() -> dict[str, Any]:
    """Inside a workspace, after its runs: criteria 1, 2, 5 and 6."""
    from ma_pmo.core import evidence

    with get_session() as s:
        ids = list(s.scalars(select(Run.id)))
    out: dict[str, Any] = dict.fromkeys(COUNTS, 0)
    out["disagree"] = []
    before = _rows()
    reports = {}
    for rid in ids:
        out["runs"] += 1
        try:
            reports[rid] = verification.build(rid)
        except Exception as e:  # noqa: BLE001  (criterion 1 counts it)
            out["disagree"].append({"run_id": rid, "error": repr(e)})
            continue
        report = reports[rid]
        if report is None:
            continue
        out["reports"] += 1
        want, got = direct(rid), said(report)
        if want == got:
            out["agree"] += 1
        else:
            out["disagree"].append({"run_id": rid, "tables": want, "report": got})
    pack = evidence.build()
    out["packs"] = 1
    out["packs_complete"] = int({r["run_id"] for r in pack["runs"]} == set(ids))
    out["rows_changed"] = sum(abs(v - before.get(k, 0)) for k, v in _rows().items())
    return out


# ---- planted faults --------------------------------------------------------------------------

def _cite(run_id: str, ev: dict[str, Any]) -> None:
    with get_session() as s:
        msg = s.scalars(select(AgentMessageRow).where(AgentMessageRow.run_id == run_id)
                        .order_by(AgentMessageRow.timestamp)).first()
        if msg is None:
            raise LookupError("the run left no message")
        if ev["kind"] == "tracker":
            project = (msg.task_ref or "").split("/", 1)[1] if "/" in (msg.task_ref or "") \
                else "PROJ-14"
            ev = {**ev, "ref": project}
        msg.evidence = [*(msg.evidence or []), ev]


def plant(fault: str, run_id: str) -> None:
    if fault == "missing_message":
        _cite(run_id, {"kind": "message", "ref": f"msg-{MARK}"})
    elif fault == "missing_lesson":
        _cite(run_id, {"kind": "knowledge", "ref": f"LL-{MARK}"})
    elif fault == "missing_field":
        _cite(run_id, {"kind": "tracker", "ref": "", "field": f"{MARK}_field"})
    elif fault in ("guardrail_blocked", "guardrail_observed"):
        enforce = fault == "guardrail_blocked"
        with get_session() as s:
            s.add(GuardrailCheck(name="schema", point="output",
                                 mode="enforce" if enforce else "observe",
                                 decision="block" if enforce else "allow", outcome="block",
                                 reason=MARK, run_id=run_id))
    elif fault == "step_failed":
        with get_session() as s:
            seq = s.scalar(select(func.max(RunStep.seq)).where(RunStep.run_id == run_id))
            s.execute(update(RunStep).where(RunStep.run_id == run_id, RunStep.seq == seq)
                      .values(status=runs.FAILED, error=MARK))
    else:
        raise ValueError(fault)


def faults() -> list[dict[str, Any]]:
    """Each fault after each built-in scenario, in its own workspace."""
    from ma_pmo.core import scenarios as catalog
    from ma_pmo.core.sandbox import sandbox
    from ma_pmo.eval import records

    out: list[dict[str, Any]] = []
    for sid in sorted(catalog.SCENARIOS):
        for fault, part in FAULTS.items():
            with records._stand_ins([0, 0]), records._telling(), sandbox("verify-eval"):
                catalog.run_spec(catalog.loaded(sid))
                with get_session() as s:
                    rid = s.scalars(select(Run.id).order_by(Run.started_at.desc())).first()
                before = verification.build(rid) if rid else None
                if rid is None or before is None:
                    out.append({"scenario": sid, "fault": fault, "error": "no run"})
                    continue
                plant(fault, rid)
                after = verification.build(rid)
                assert after is not None
            others = [p for p in verification.PARTS if p != part]
            out.append({
                "scenario": sid, "fault": fault, "part": part,
                "eligible": not before[part]["attention"],
                "named": len(after[part]["attention"]) > len(before[part]["attention"])
                and any(MARK in a for a in after[part]["attention"]),
                "elsewhere": [p for p in others
                              if after[p]["attention"] != before[p]["attention"]]})
    return out


# ---- the run -------------------------------------------------------------------------------

def _add(total: dict[str, Any], got: dict[str, Any]) -> None:
    for k, v in got.items():
        total[k] = total.get(k, 0 if not isinstance(v, list) else []) + v


def scenarios() -> dict[str, Any]:
    from ma_pmo.core import scenarios as catalog
    from ma_pmo.core.sandbox import sandbox
    from ma_pmo.eval import records

    total: dict[str, Any] = {}
    for sid in sorted(catalog.SCENARIOS):
        with records._stand_ins([0, 0]), records._telling(), sandbox("verify-eval"):
            catalog.run_spec(catalog.loaded(sid))
            _add(total, inspect())
    return total


def review_cases(run: Callable[..., dict[str, Any]] | None = None) -> dict[str, Any]:
    from ma_pmo.eval import records, review

    run = run or review.run_with
    total: dict[str, Any] = {}
    for case in review.cases():
        with records._stand_ins([0, 0]), records._telling():
            got = run(review.portfolio(case), review.workflow("+alternatives"),
                      alternatives=True, inspect=inspect)
        _add(total, got["inspected"])
    return total


def _share(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def evaluate() -> dict[str, Any]:
    parts = {"scenarios": scenarios(), "review_cases": review_cases()}
    t: dict[str, Any] = {}
    for got in parts.values():
        _add(t, got)
    planted = faults()
    eligible = [f for f in planted if f.get("eligible")]
    crit = {
        "reported": _share(t["reports"], t["runs"]),
        "agree": _share(t["agree"], t["reports"]),
        "named": _share(sum(f["named"] for f in eligible), len(eligible)),
        "elsewhere": sum(bool(f.get("elsewhere")) for f in planted),
        "rows_changed": t["rows_changed"],
        "packs": _share(t["packs_complete"], t["packs"]),
    }
    ok = {"reported": crit["reported"] == 1.0, "agree": crit["agree"] == 1.0,
          "named": crit["named"] == 1.0, "elsewhere": crit["elsewhere"] == 0,
          "rows_changed": crit["rows_changed"] == 0, "packs": crit["packs"] == 1.0}
    return {"parts": {k: {c: v[c] for c in COUNTS} for k, v in parts.items()},
            "disagree": t["disagree"], "faults": planted,
            "not_eligible": len(planted) - len(eligible),
            "criteria": {k: {"value": crit[k], "pass": ok[k]} for k in crit},
            "adopted": all(ok.values())}


LABELS = {"reported": "1 runs with a report", "agree": "2 reports that agree with the tables",
          "named": "3 planted faults named in the right part",
          "elsewhere": "4 planted faults that changed another part",
          "rows_changed": "5 rows changed by reading every report",
          "packs": "6 evidence packs with a line for every run"}


def _fmt(v: Any) -> str:
    return "–" if v is None else f"{v * 100:.1f}%" if isinstance(v, float) else str(v)


def to_markdown(r: dict[str, Any]) -> str:
    lines = ["| part | " + " | ".join(COUNTS) + " |", "|---|" + "---:|" * len(COUNTS)]
    lines += [f"| {n} | " + " | ".join(str(g[c]) for c in COUNTS) + " |"
              for n, g in r["parts"].items()]
    by_fault: dict[str, list[int]] = {}
    for f in r["faults"]:
        cell = by_fault.setdefault(f["fault"], [0, 0, 0, 0])
        cell[0] += 1
        cell[1] += bool(f.get("eligible"))
        cell[2] += bool(f.get("eligible") and f.get("named"))
        cell[3] += bool(f.get("elsewhere"))
    lines += ["", "| fault | planted | part clean before | named | changed another part |",
              "|---|---:|---:|---:|---:|"]
    lines += [f"| {k} | {a} | {b} | {c} | {d} |" for k, (a, b, c, d) in by_fault.items()]
    lines += ["", "| criterion | value | pass |", "|---|---:|---|"]
    for k, c in r["criteria"].items():
        lines.append(f"| {LABELS[k]} | {_fmt(c['value'])} | {'yes' if c['pass'] else '**no**'} |")
    if r["disagree"]:
        lines += ["", f"Disagreements: {r['disagree'][:5]}"]
    lines += ["", f"Adopted: {'yes' if r['adopted'] else 'no'}"]
    return "\n".join(lines)
