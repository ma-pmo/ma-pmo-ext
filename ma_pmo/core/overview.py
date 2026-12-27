# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""What a PMO needs first: which projects need attention, and why (UI/UX revamp, phase 1).

`build(scope)` gathers, for one portfolio, what the agents and people have left in MA-PMO:

- per project: progress, SPI, forecast finish against the deadline (`reports/facts.py`), the
  latest open risk A4 rated, unstaffed work from the latest allocation, pending approvals and
  missed commitments;
- a **health score** per project from those, by a fixed rule (below), with every part's value,
  points, weight and source, so a person can see why a project is where it is;
- what needs a person: projects forecast past their deadline or past a tolerance, unstaffed
  work, approvals waiting, high or critical risks, missed commitments.

The score is arithmetic on recorded facts, not a model's judgement:

- schedule, 40%: SPI ≥ 1.0 gives 100, ≥ 0.9 75, ≥ 0.8 50, below 25, not computed 50; at most
  40 once the forecast finish is past the deadline;
- risk, 30%: the latest open risk: none 100, low 90, medium 60, high 30, critical 0;
- resources, 15%: 100 minus the share of the remaining work left unstaffed;
- decisions, 15%: 100, minus 15 per approval waiting and 25 per missed commitment, at least 0.

80 and above is healthy, 60 to 79 needs watching, below 60 is at risk.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from ma_pmo.core.times import iso

WEIGHTS = {"schedule": 0.40, "risk": 0.30, "resources": 0.15, "decisions": 0.15}
BANDS = ((80, "healthy"), (60, "watch"), (0, "at_risk"))
RISK_POINTS = {"none": 100, "low": 90, "medium": 60, "high": 30, "critical": 0}
LATE_CAP = 40  # schedule points at most, once the forecast finish is past the deadline
APPROVAL_POINTS, COMMITMENT_POINTS = 15, 25
APPROVAL_LATE_DAYS = 2  # an approval waiting longer than this is late


def _schedule(spi: float | None, slack: int | None) -> int:
    if spi is None:
        points = 50
    elif spi >= 1.0:
        points = 100
    elif spi >= 0.9:
        points = 75
    elif spi >= 0.8:
        points = 50
    else:
        points = 25
    return min(points, LATE_CAP) if slack is not None and slack < 0 else points


def band(score: float) -> str:
    return next(name for floor, name in BANDS if score >= floor)


def health(spi: float | None, slack: int | None, severity: str | None, unstaffed_pct: float,
           approvals: int, missed: int) -> dict[str, Any]:
    """The score with every part: its value, points, weight and where the value comes from."""
    parts: list[dict[str, Any]] = [
        {"key": "schedule", "value": {"spi": spi, "slack_days": slack},
         "points": _schedule(spi, slack), "source": "schedule.v1 and the tracker (SPI, forecast)"},
        {"key": "risk", "value": severity or "none",
         "points": RISK_POINTS.get(severity or "none", 60), "source": "A4's latest open risk"},
        {"key": "resources", "value": unstaffed_pct,
         "points": max(0, round(100 - unstaffed_pct)), "source": "A3's latest allocation"},
        {"key": "decisions", "value": {"approvals": approvals, "missed_commitments": missed},
         "points": max(0, 100 - APPROVAL_POINTS * approvals - COMMITMENT_POINTS * missed),
         "source": "the approval queue and commitments"},
    ]
    for p in parts:
        p["weight"] = WEIGHTS[p["key"]]
    score = round(sum(p["points"] * p["weight"] for p in parts))
    return {"score": score, "band": band(score), "parts": parts}


def _latest_allocation(scope: str) -> dict[str, Any]:
    from ma_pmo.db.models import AgentMessageRow
    from ma_pmo.db.session import get_session

    with get_session() as s:
        rows = s.scalars(select(AgentMessageRow).where(AgentMessageRow.task_ref == scope)
                         .order_by(AgentMessageRow.timestamp.desc()).limit(200)).all()
        for row in rows:
            if (row.payload or {}).get("schema") == "allocation.v1":
                return {"data": (row.payload or {}).get("data") or {},
                        "at": iso(row.timestamp), "message_id": row.message_id}
    return {}


def _open_risks(scope: str) -> dict[str, dict[str, Any]]:
    """The latest open (not yet materialized) risk per project."""
    from ma_pmo.db.models import Project, Risk
    from ma_pmo.db.session import get_session

    out: dict[str, dict[str, Any]] = {}
    with get_session() as s:
        rows = s.scalars(select(Risk).where(
            Risk.materialized_at.is_(None),
            Risk.project_id.in_(select(Project.id).where(Project.portfolio_id == scope)))
            .order_by(Risk.detected_at.desc())).all()
        for r in rows:
            out.setdefault(r.project_id, {"severity": r.severity, "signal": r.signal,
                                          "mitigation": r.mitigation,
                                          "detected_at": iso(r.detected_at),
                                          "assessment": r.assessment})
    return out


def _remaining(project: dict) -> float:
    return sum(t.get("effort", 0.0) * (1 - t.get("percent_complete", 0.0) / 100)
               for t in project.get("tasks", []))


def build(scope: str, now: datetime | None = None) -> dict[str, Any]:
    from ma_pmo.core import commitments, hitl
    from ma_pmo.integrations.registry import get_tracker
    from ma_pmo.reports import facts as report_facts

    now = now or datetime.now(UTC)
    status = get_tracker().get_portfolio_status(scope)
    rows = {p["project_id"]: p for p in status.get("projects", [])}
    facts = report_facts.build(status, None)
    risks = _open_risks(scope)
    allocation = _latest_allocation(scope)
    unstaffed: dict[str, float] = {}
    for u in (allocation.get("data") or {}).get("unstaffed") or []:
        unstaffed[u["project_id"]] = unstaffed.get(u["project_id"], 0.0) + u["remaining_hours"]

    pending = [p for p in hitl.list_pending()
               if p["task_ref"] == scope or p["task_ref"].startswith(f"{scope}/")]
    waiting: dict[str, int] = {}
    ages = []
    for p in pending:
        pid = p["task_ref"].split("/", 1)[1] if "/" in p["task_ref"] else ""
        waiting[pid] = waiting.get(pid, 0) + 1
        asked = datetime.fromisoformat(p["requested_at"])
        asked = asked if asked.tzinfo else asked.replace(tzinfo=UTC)
        ages.append((now - asked).total_seconds() / 86400)
    missed = [c for c in commitments.list_open(state=commitments.VIOLATED)
              if not c["project_id"] or c["project_id"] in rows]
    missed_by: dict[str, int] = {}
    for c in missed:
        missed_by[c["project_id"] or ""] = missed_by.get(c["project_id"] or "", 0) + 1

    projects: list[dict[str, Any]] = []
    for line in facts.projects:
        pid = line.project_id
        left = _remaining(rows.get(pid, {}))
        pct = round(100 * unstaffed.get(pid, 0.0) / left, 1) if left > 0 else 0.0
        projects.append({
            "project_id": pid, "status": line.status, "percent_complete": line.percent_complete,
            "spi": line.spi, "deadline": line.deadline, "forecast_finish": line.forecast_finish,
            "slack_days": line.slack_days, "risk": risks.get(pid),
            "unstaffed_pct": pct, "approvals": waiting.get(pid, 0),
            "missed_commitments": missed_by.get(pid, 0),
            "health": health(line.spi, line.slack_days, (risks.get(pid) or {}).get("severity"),
                             pct, waiting.get(pid, 0), missed_by.get(pid, 0))})
    projects.sort(key=lambda p: p["health"]["score"])

    breached = {(t.project_id, t.dimension): t for t in facts.tolerances if t.breached}
    attention = {
        "late": [{"project_id": p["project_id"], "slack_days": p["slack_days"],
                  "forecast_finish": p["forecast_finish"], "deadline": p["deadline"],
                  "tolerance": [d for (pid, d) in breached if pid == p["project_id"]]}
                 for p in projects if (p["slack_days"] is not None and p["slack_days"] < 0)
                 or any(pid == p["project_id"] for pid, _ in breached)],
        "resources": [{"project_id": p["project_id"], "unstaffed_pct": p["unstaffed_pct"]}
                      for p in projects if p["unstaffed_pct"] > 0],
        "overloads": (allocation.get("data") or {}).get("overload_alerts") or [],
        "approvals": {"waiting": len(pending),
                      "late": sum(1 for a in ages if a > APPROVAL_LATE_DAYS),
                      "oldest_days": round(max(ages), 1) if ages else None},
        "risks": [{"project_id": pid, **r} for pid, r in risks.items()
                  if r["severity"] in ("high", "critical")],
        "commitments": [{"id": c["id"], "project_id": c["project_id"],
                         "consequent": c["consequent"], "due": c["due"],
                         "debtor": c["debtor"], "escalation": c["escalation"]}
                        for c in missed],
    }
    counts = {"projects": len(projects)}
    for _, name in BANDS:
        counts[name] = sum(1 for p in projects if p["health"]["band"] == name)
    return {"scope": scope, "as_of": facts.as_of, "counts": counts, "attention": attention,
            "projects": projects, "allocation_at": allocation.get("at"),
            "method": {"weights": WEIGHTS, "bands": [{"from": f, "band": b} for f, b in BANDS],
                       "risk_points": RISK_POINTS, "late_cap": LATE_CAP,
                       "approval_points": APPROVAL_POINTS,
                       "commitment_points": COMMITMENT_POINTS,
                       "approval_late_days": APPROVAL_LATE_DAYS}}
