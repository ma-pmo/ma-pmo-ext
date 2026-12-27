# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Approvals grouped into the problems behind them, one case per project.

Agents run again and again, so the queue fills with the same few questions. `build(scope)` groups
what is waiting by project, and inside a project by question: the kind and subject of the
decision (`decisions.describe`), so every gate review of PROJ-31's G3 is one question. The newest
request of a question is the one a person answers; the earlier ones are its `repeats`, which
`hitl.resolve(..., close_repeats=True)` closes with it. A request that a paused run is waiting on
is always a question of its own, because answering it decides whether that run goes on.

Each case also carries what the agents found about the project, as facts with the agent they
come from, and the two sides when they disagree. Nothing here is a model's judgement, and nothing
is stored: it is read from the queue, the tracker, the allocations and the commitments.
"""
from __future__ import annotations

from typing import Any

from ma_pmo.core import decisions, duties, overview

HIGH = ("high", "critical")


def question_of(payload: dict[str, Any] | None, task_ref: str) -> tuple[str, str, str]:
    """(kind, subject, title) of the question a request asks."""
    payload = payload or {}
    return decisions.describe(payload.get("schema"), payload.get("data") or {}, task_ref)


def challenged(item: dict[str, Any]) -> bool:
    return bool((item.get("review") or {}).get("challenges"))


def _questions(items: list[dict[str, Any]], waiting_runs: dict[int, str]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for item in items:
        kind, subject, _ = question_of(item["payload"], item["task_ref"])
        run = waiting_runs.get(item["approval_id"], "")
        groups.setdefault((kind, subject, run), []).append(item)
    out = []
    for (kind, subject, run), found in groups.items():
        found.sort(key=lambda i: (i["requested_at"], i["approval_id"]))
        newest = found[-1]
        out.append({
            "kind": kind, "subject": subject,
            "title": question_of(newest["payload"], newest["task_ref"])[2],
            "repeats": len(found) - 1, "paused_run": run or None,
            # a reason is needed when a reviewer challenged this request or one it repeats
            "needs_reason": any(challenged(i) for i in found),
            "two_people": duties.needs_two(
                kind, (newest["payload"].get("data") or {}).get("severity"),
                bool(newest.get("exception"))), **newest})
    order = {"gate": 0, "schedule": 1, "risk": 2}
    return sorted(out, key=lambda q: (order.get(q["kind"], 3), q["subject"]))


def _paused(approval_ids: list[int]) -> dict[int, str]:
    """approval id -> the run waiting on it."""
    from sqlalchemy import select

    from ma_pmo.core import runs
    from ma_pmo.db.models import Approval, Run
    from ma_pmo.db.session import get_session

    with get_session() as s:
        return {a: r for a, r in s.execute(
            select(Approval.id, Run.id).join(Run, Approval.run_id == Run.id)
            .where(Approval.id.in_(approval_ids), Run.status == runs.WAITING)).all()}


def _findings(line: dict[str, Any], tasks: list[dict[str, Any]], people: list[dict[str, Any]],
              missed: list[dict[str, Any]]) -> list[dict[str, Any]]:
    done = {t["task_id"] for t in tasks if t.get("percent_complete", 0) >= 100}
    waits = [{"task_id": t["task_id"], "for": [d for d in t.get("deps") or [] if d not in done]}
             for t in tasks if t["task_id"] not in done]
    out: list[dict[str, Any]] = [{
        "agent": "A2", "kind": "schedule", "forecast_finish": line["forecast_finish"],
        "deadline": line["deadline"], "slack_days": line["slack_days"], "spi": line["spi"],
        "waiting_tasks": [w for w in waits if w["for"]]}]
    pid = line["project_id"]
    for person in people:
        over = [c for c in person["cells"] if c["pct"] > 100 and pid in c["projects"]]
        if over:
            out.append({"agent": "A3", "kind": "overload", "person": person["id"],
                        "weeks": [c["week"] for c in over], "peak_pct": max(c["pct"] for c in over),
                        "other_projects": sorted({p for c in over for p in c["other_projects"]})})
    if line["unstaffed_pct"] > 0:
        out.append({"agent": "A3", "kind": "unstaffed", "pct": line["unstaffed_pct"]})
    if line["risk"]:
        out.append({"agent": "A4", "kind": "risk", "severity": line["risk"]["severity"],
                    "probability": (line["risk"].get("assessment") or {}).get("probability")})
    out += [{"agent": None, "kind": "missed", "text": c["consequent"], "debtor": c["debtor"],
             "due": c["due"]} for c in missed if c["project_id"] == pid]
    return out


def _split(questions: list[dict[str, Any]], line: dict[str, Any] | None) -> dict[str, Any] | None:
    """The agents for and against letting a gate through; None when no gate is asked about or
    nobody is against it."""
    gate = next((q for q in questions if q["kind"] == "gate"
                 and (q["payload"].get("data") or {}).get("decision") != "fail"), None)
    if gate is None:
        return None
    data = gate["payload"].get("data") or {}
    against: list[dict[str, Any]] = []
    risk = (line or {}).get("risk") or {}
    if risk.get("severity") in HIGH:
        against.append({"agent": "A4", "severity": risk["severity"],
                        "probability": (risk.get("assessment") or {}).get("probability")})
    # the owner's own check restates what it was told; the reviewer's voice is the dissent
    seen = {a["agent"] for a in against}
    for c in (gate.get("review") or {}).get("challenges") or []:
        if c["agent"] not in seen | {gate["sender"]}:
            seen.add(c["agent"])
            against.append({"agent": c["agent"], "constraint": c.get("constraint"),
                            "rationale": c.get("rationale")})
    if not against:
        return None
    return {"gate": data.get("gate"), "for": [{
        "agent": gate["sender"], "decision": data.get("decision"),
        "conditions": data.get("conditions") or [],
        "checklist": data.get("checklist") or []}], "against": against}


def build(scope: str) -> dict[str, Any]:
    from ma_pmo.core import commitments, hitl, resources
    from ma_pmo.integrations.registry import get_tracker

    pending = [p for p in hitl.list_pending()
               if p["task_ref"] == scope or p["task_ref"].startswith(f"{scope}/")]
    summary = overview.build(scope)
    lines = {p["project_id"]: p for p in summary["projects"]}
    tasks = {p["project_id"]: p.get("tasks") or []
             for p in get_tracker().get_portfolio_status(scope).get("projects", [])}
    people = resources.load(scope)["resources"]
    missed = commitments.list_open(state=commitments.VIOLATED)
    paused = _paused([p["approval_id"] for p in pending])

    by_project: dict[str | None, list[dict[str, Any]]] = {}
    for item in pending:
        pid = item["task_ref"].split("/", 1)[1] if "/" in item["task_ref"] else (
            (item["payload"].get("data") or {}).get("project_id"))
        by_project.setdefault(pid or None, []).append(item)

    cases: list[dict[str, Any]] = []
    for pid, items in by_project.items():
        line = lines.get(pid or "")
        questions = _questions(items, paused)
        cases.append({
            "project_id": pid, "waiting": len(items), "questions": questions,
            "needs_reason": any(q["needs_reason"] for q in questions),
            "project": line, "split": _split(questions, line),
            "findings": _findings(line, tasks.get(line["project_id"], []), people, missed)
            if line else []})
    # the least healthy project first; what belongs to no project last
    cases.sort(key=lambda c: (c["project"] is None,
                              c["project"]["health"]["score"] if c["project"] else 0))
    return {"scope": scope, "as_of": summary["as_of"], "waiting": len(pending), "cases": cases,
            "clear": [{"project_id": p["project_id"], "slack_days": p["slack_days"],
                       "risk": (p["risk"] or {}).get("severity")}
                      for p in summary["projects"] if p["project_id"] not in by_project]}
