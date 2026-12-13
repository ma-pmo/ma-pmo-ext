"""Projects, their milestones and a what-if for a late task (UI/UX phase 2).

- `detail(scope, pid)`: the project's health (core/overview.py), its milestones (planned start
  and finish, the deadline, the forecast finish, the latest review of each gate), its tasks with
  the remaining-work schedule, and what is open on it (risk, approvals, missed commitments).
- **Float of the remaining work.** The critical path method (agents/cpm.py) over the work still
  to do: a task's duration is its remaining effort at 8 hours a day, and a finished task takes
  none. It tells which open tasks are on the critical path and how many days the others can
  slip without moving the finish. Its own finish date is not shown: one person working 8 hours
  a day on each task is a simplification, and the forecast finish (SPI, `reports/facts.py`)
  stays the one date the dashboard uses.
- `what_if(scope, pid, task, days)`: that task `days` longer. The project finishes later by the
  delay minus the task's float, if that is positive, counted from the forecast finish. This is
  arithmetic on the plan, not a forecast from data.
"""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select

from ma_pmo.agents.cpm import HOURS_PER_DAY, CpmResult, compute_cpm


def _remaining_tasks(project: dict, extra: dict[str, int] | None = None) -> list[dict]:
    """Tasks with their remaining effort (plus `extra` days for some), for the CPM."""
    out = []
    for t in project.get("tasks", []):
        left = t.get("effort", 0.0) * (1 - t.get("percent_complete", 0.0) / 100)
        done = t.get("percent_complete", 0.0) >= 100
        days = 0 if done else max(1, math.ceil(left / HOURS_PER_DAY))
        days += (extra or {}).get(t["task_id"], 0)
        # compute_cpm turns effort into days (at least one); 0 days stays 0 below
        out.append({**t, "effort": days * HOURS_PER_DAY, "_days": days})
    return out


def _schedule(project: dict, extra: dict[str, int] | None = None) -> CpmResult:
    result = compute_cpm(_remaining_tasks(project, extra))
    days = {t["task_id"]: t["_days"] for t in _remaining_tasks(project, extra)}
    if any(d == 0 for d in days.values()):  # finished tasks take no time: run the passes again
        for t in result.tasks:
            t.duration = days[t.task_id]
        _passes(result)
    return result


def _passes(result: CpmResult) -> None:
    """Forward and backward passes again, after durations changed (same order as computed)."""
    by = {t.task_id: t for t in result.tasks}
    for t in result.tasks:
        t.early_start = max((by[d].early_finish for d in t.deps if d in by), default=0)
        t.early_finish = t.early_start + t.duration
    end = max((t.early_finish for t in result.tasks), default=0)
    for t in reversed(result.tasks):
        after = [o for o in result.tasks if t.task_id in o.deps]
        t.late_finish = min((s.late_start for s in after), default=end)
        t.late_start = t.late_finish - t.duration
    result.project_duration = end
    result.critical_path = [t.task_id for t in sorted(result.tasks, key=lambda x: x.early_start)
                            if t.slack == 0 and t.duration > 0]


def _project(scope: str, pid: str) -> dict | None:
    from ma_pmo.integrations.registry import get_tracker

    status = get_tracker().get_portfolio_status(scope)
    return next((p for p in status.get("projects", []) if p["project_id"] == pid), None)


def _gates(scope: str, pid: str) -> list[dict[str, Any]]:
    """The latest review of each gate for this project."""
    from ma_pmo.core.times import iso
    from ma_pmo.db.models import AgentMessageRow
    from ma_pmo.db.session import get_session

    latest: dict[str, dict[str, Any]] = {}
    with get_session() as s:
        rows = s.scalars(select(AgentMessageRow)
                         .where(AgentMessageRow.task_ref == f"{scope}/{pid}")
                         .order_by(AgentMessageRow.timestamp.desc()).limit(500)).all()
        for r in rows:
            payload = r.payload or {}
            if payload.get("schema") != "gate_review.v1":
                continue
            data = payload.get("data") or {}
            latest.setdefault(data.get("gate", ""), {
                "gate": data.get("gate"), "decision": data.get("decision"),
                "conditions": data.get("conditions") or [], "at": iso(r.timestamp),
                "message_id": r.message_id})
    return sorted(latest.values(), key=lambda g: g["gate"] or "")


def detail(scope: str, pid: str, today: date | None = None) -> dict[str, Any] | None:
    from ma_pmo.agents import evm
    from ma_pmo.agents.evm import as_of_date
    from ma_pmo.core import overview

    project = _project(scope, pid)
    if project is None:
        return None
    today = today or as_of_date()
    summary: dict[str, Any] = next(
        (p for p in overview.build(scope)["projects"] if p["project_id"] == pid), {})
    plan = _schedule(project)
    by = {t["task_id"]: t for t in project.get("tasks", [])}
    tasks = [{"task_id": t.task_id, "wbs": t.wbs, "effort": by[t.task_id].get("effort", 0.0),
              "percent_complete": by[t.task_id].get("percent_complete", 0.0),
              "deps": t.deps, "remaining_days": t.duration,
              "float_days": t.slack if t.duration else None,
              "critical": t.task_id in plan.critical_path} for t in plan.tasks]
    deadline = project.get("deadline")
    milestones = [
        {"key": "planned_start", "date": project.get("planned_start")},
        {"key": "planned_finish", "date": project.get("planned_finish")},
        {"key": "forecast_finish", "date": summary.get("forecast_finish")},
        {"key": "deadline", "date": deadline},
    ]
    for m in milestones:
        m["late"] = bool(m["key"] == "forecast_finish" and m["date"]
                         and deadline and m["date"] > deadline)
    return {"project_id": pid, "scope": scope, "as_of": today.isoformat(),
            "status": project.get("status"), "skill": project.get("skill"),
            "percent_complete": summary.get("percent_complete"), "spi": summary.get("spi"),
            "slack_days": summary.get("slack_days"), "health": summary.get("health"),
            "risk": summary.get("risk"), "approvals": summary.get("approvals", 0),
            "missed_commitments": summary.get("missed_commitments", 0),
            "unstaffed_pct": summary.get("unstaffed_pct", 0.0),
            "milestones": milestones, "gates": _gates(scope, pid),
            "cost": evm.cost(project),
            "tasks": tasks, "critical_path": plan.critical_path,
            "probabilistic": _probabilistic(project, today)}


def _probabilistic(project: dict, today: date) -> dict[str, Any] | None:
    """The burn-up forecast from the release profiles, if a model file is set (roadmap 16)."""
    from ma_pmo.agents import schedule_mc

    try:
        return schedule_mc.forecast(project, today)
    except (OSError, ValueError, KeyError):  # an unreadable model: the page goes on without it
        return None


def what_if(scope: str, pid: str, task: str, days: int,
            today: date | None = None) -> dict[str, Any] | None:
    """The project's remaining-work finish if `task` took `days` longer."""
    from ma_pmo.agents.evm import as_of_date

    project = _project(scope, pid)
    found = next((t for t in (project or {}).get("tasks", []) if t["task_id"] == task), None)
    if project is None or found is None:
        return None
    if found.get("percent_complete", 0.0) >= 100:
        raise ValueError(f"{task} is finished: it cannot be late")
    today = today or as_of_date()
    before, after = _schedule(project), _schedule(project, {task: days})
    from ma_pmo.agents import evm

    float_days = next(t.slack for t in before.tasks if t.task_id == task)
    delay = after.project_duration - before.project_duration
    deadline = project.get("deadline")
    base = evm.forecast(project, evm.spi(project, today)) or project.get("planned_finish")
    finish = ((date.fromisoformat(base) + timedelta(days=delay)).isoformat() if base else None)
    return {"project_id": pid, "task_id": task, "delay_days": days,
            "float_days": float_days, "was_critical": task in before.critical_path,
            "finish_before": base, "finish_after": finish, "project_delay_days": delay,
            "deadline": deadline,
            "past_deadline_days": ((date.fromisoformat(finish) - date.fromisoformat(deadline)).days
                                   if deadline and finish else None),
            "critical_path_after": after.critical_path}


def list_projects(scope: str) -> list[dict[str, Any]]:
    """The portfolio's projects with their health, lowest first (core/overview.py)."""
    from ma_pmo.core import overview

    return overview.build(scope)["projects"]
