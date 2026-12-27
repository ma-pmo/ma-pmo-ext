# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Resource load by week, for the heatmap (UI/UX phase 4).

`load(scope)`: every person in the resource table, week by week over A3's planning horizon
(12 weeks from the portfolio's plan start), with the hours that week holds:

- **this portfolio**: A3's stored allocation for the portfolio's projects, per project;
- **other portfolios**: allocations stored for any other project;
- **calendar**: busy hours from the person's calendar (`MA_PMO_CALENDAR_DIR`), when set.

Load is all three over the person's weekly capacity. A3 fills only the hours a person has free,
so this portfolio alone never pushes anyone past 100%: more than 100% means another portfolio
or the calendar took hours after A3 last ran. Work A3 could not staff has no person and no week;
it is listed apart, per project and skill, from A3's latest `allocation.v1`.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import select

# load bands, by share of weekly capacity
OVER, FULL, BUSY, LIGHT, FREE = "over", "full", "busy", "light", "free"


def band(pct: float) -> str:
    if pct > 100:
        return OVER
    if pct >= 90:
        return FULL
    if pct >= 50:
        return BUSY
    return LIGHT if pct > 0 else FREE


def load(scope: str) -> dict[str, Any]:
    from ma_pmo.agents.allocation import _week_labels
    from ma_pmo.connectors.calendar import get_calendar
    from ma_pmo.core import overview
    from ma_pmo.db.models import Allocation, Project, Resource
    from ma_pmo.db.session import get_session
    from ma_pmo.integrations.registry import get_tracker

    status = get_tracker().get_portfolio_status(scope)
    weeks = _week_labels(status.get("plan_start"))
    calendar = get_calendar()
    with get_session() as s:
        ours = {p["project_id"] for p in status.get("projects", [])}
        ours |= set(s.scalars(select(Project.id).where(Project.portfolio_id == scope)).all())
        people = [(r.id, r.skill, r.capacity)
                  for r in s.scalars(select(Resource).order_by(Resource.skill, Resource.id))]
        booked = [(a.resource_id, a.week, a.project_id, a.hours)
                  for a in s.scalars(select(Allocation).where(Allocation.week.in_(weeks)))]

    here: dict[tuple[str, str], dict[str, float]] = {}
    other: dict[tuple[str, str], dict[str, float]] = {}
    for resource_id, week, project_id, hours in booked:
        cell = (here if project_id in ours else other).setdefault((resource_id, week), {})
        cell[project_id] = cell.get(project_id, 0.0) + hours

    rows = []
    for person, skill, capacity in people:
        cells: list[dict[str, Any]] = []
        pcts: list[int] = []
        mine = 0.0
        for week in weeks:
            projects = here.get((person, week), {})
            elsewhere = other.get((person, week), {})
            busy = calendar.busy_hours(person, week) if calendar is not None else 0.0
            total = sum(projects.values()) + sum(elsewhere.values()) + busy
            pct = round(total / capacity * 100) if capacity else 0
            pcts.append(pct)
            mine += sum(projects.values())
            cells.append({"week": week, "projects": projects,
                          "other": round(sum(elsewhere.values()), 1),
                          "other_projects": elsewhere, "calendar": busy,
                          "hours": round(total, 1), "pct": pct, "band": band(pct)})
        rows.append({"id": person, "skill": skill, "capacity": capacity, "cells": cells,
                     "hours_here": round(mine, 1), "peak_pct": max(pcts, default=0),
                     "weeks_over": sum(band(x) == OVER for x in pcts)})

    allocation = overview._latest_allocation(scope)
    unstaffed = (allocation.get("data") or {}).get("unstaffed") or []
    return {"scope": scope, "weeks": weeks, "resources": rows,
            "unstaffed": [{"project_id": u["project_id"], "skill": u["skill"],
                           "hours": u["remaining_hours"], "reason": u["reason"]}
                          for u in unstaffed],
            "allocated_at": allocation.get("at"), "calendar": calendar is not None,
            "bands": {"over": "> 100%", "full": "90-100%", "busy": "50-89%",
                      "light": "1-49%", "free": "0%"}}
