# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Per-task features for sprint delivery, from the sprint a tracker returns (roadmap 13, step 3).

docs/SPRINT-EVAL.md. The benchmark (`benchmark/sprint_eval.py`, on `SprintReplayTracker`) and the
product call this function on the same shape, so what is measured is what would run:

    {"sprint": {"start", "end", "board_history": [rate, ...]},
     "tasks": [{"task_id", "status", "type", "priority", "assignee", "created",
                "status_changed", "percent_complete", "story_points", "sprints_before"}]}

- `started`, `in_review`, `priority`, `bug`, `feature`, `task`, `age_days`,
  `since_status_days`, `has_assignee`: the task, as A4's (`risk_features.py`);
- `assignee_load`: that assignee's open tasks in the sprint;
- `has_points`, `story_points`: the task's story points (-1 when none);
- `sprints_before`: completed sprints the task was in before this one;
- `elapsed_share`, `days_left`, `sprint_length_days`: the sprint's dates and now;
- `sprint_open`, `sprint_open_points`, `sprint_done_share`, `sprint_started_share`: the
  sprint's tasks now: open ones, their points, the share resolved, the share of open ones
  started;
- `board_prior_sprints`, `board_prior_completion_rate`: the board's past sprints given (-1 when
  none).

A task is open when `percent_complete` < 100.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from typing import Any

from ma_pmo.agents.risk_features import PRIORITY

NAMES = ("started", "in_review", "priority", "bug", "feature", "task", "age_days",
         "since_status_days", "has_assignee", "assignee_load", "has_points", "story_points",
         "sprints_before", "elapsed_share", "days_left", "sprint_length_days", "sprint_open",
         "sprint_open_points", "sprint_done_share", "sprint_started_share",
         "board_prior_sprints", "board_prior_completion_rate")
NO_HISTORY = tuple(n for n in NAMES if n not in ("since_status_days", "sprints_before"))


def _day(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def _time(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value)) if value else None
    except ValueError:
        return None


def _points(t: dict[str, Any]) -> float | None:
    v = t.get("story_points")
    return float(v) if isinstance(v, int | float) else None


def task_features(sprint: dict[str, Any], now: datetime) -> dict[str, dict[str, float]]:
    """Features of every open task of the sprint, by task id."""
    meta = sprint.get("sprint") or {}
    start, end = _time(meta.get("start")), _time(meta.get("end"))
    if start is None or end is None:
        return {}
    tasks = sprint.get("tasks") or []
    open_tasks = [t for t in tasks if float(t.get("percent_complete", 0)) < 100]
    if not open_tasks:
        return {}
    length = (end - start).total_seconds() / 86400
    today = now.date()
    load = Counter(t.get("assignee") for t in open_tasks if t.get("assignee"))
    history = [float(r) for r in meta.get("board_history") or []]
    started_open = sum(float(t.get("percent_complete", 0)) > 0 for t in open_tasks)
    common = {
        "elapsed_share": round((now - start).total_seconds() / 86400 / length, 4)
        if length > 0 else 1.0,
        "days_left": round((end - now).total_seconds() / 86400, 2),
        "sprint_length_days": round(length, 2),
        "sprint_open": float(len(open_tasks)),
        "sprint_open_points": sum(p for t in open_tasks if (p := _points(t)) is not None),
        "sprint_done_share": (len(tasks) - len(open_tasks)) / len(tasks),
        "sprint_started_share": started_open / len(open_tasks),
        "board_prior_sprints": float(len(history)),
        "board_prior_completion_rate": sum(history) / len(history) if history else -1.0,
    }
    out = {}
    for t in open_tasks:
        status = str(t.get("status") or "").lower()
        kind = str(t.get("type") or "").lower()
        created = _day(t.get("created")) or today
        changed = _day(t.get("status_changed")) or created
        assignee = t.get("assignee")
        pts = _points(t)
        out[str(t["task_id"])] = {
            "started": float(float(t.get("percent_complete", 0)) > 0),
            "in_review": float(any(w in status for w in ("review", "resolved", "verif"))),
            "priority": float(PRIORITY.get(str(t.get("priority") or "").lower(), 2)),
            "bug": float("bug" in kind),
            "feature": float(any(w in kind for w in ("feature", "improvement", "story"))),
            "task": float("task" in kind),
            "age_days": float((today - created).days),
            "since_status_days": float((today - changed).days),
            "has_assignee": float(bool(assignee)),
            "assignee_load": float(load.get(assignee, 0)) if assignee else 0.0,
            "has_points": float(pts is not None),
            "story_points": pts if pts is not None else -1.0,
            "sprints_before": float(t.get("sprints_before") or 0),
            **common,
        }
    return out
