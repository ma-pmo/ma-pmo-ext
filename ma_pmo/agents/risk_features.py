# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Per-task features for A4's learned slip scorer, from the project a tracker returns.

Roadmap 13 (docs/PREDICT-EVAL.md). The benchmark (`benchmark/predict.py`) and A4 call the same
function on the same project shape (`get_portfolio_status`), so what is measured on the replay is
what runs in the product. They are the issue-delay literature's features (`benchmark/features.py`)
that a tracker can supply without change history: `status_changes` and `reschedules` are left out.

| feature | from the project |
|---|---|
| `started`, `in_review` | `percent_complete` > 0; status mentions review, resolved, verif |
| `priority` | 0 (trivial) … 4 (blocker); 2 when unknown |
| `bug`, `feature`, `task` | the task's `type` |
| `age_days` | days from the task's `created` to today |
| `days_left` | days from today to the project's deadline |
| `since_status_days` | days since the task's `status_changed` (else its creation) |
| `blocked_by_open`, `blocks` | open tasks it waits for; open tasks waiting for it |
| `has_assignee`, `assignee_load` | an assignee; that assignee's open tasks in the project |
| `has_estimate` | the task's `has_estimate` |
| `release_open`, `release_open_share` | open tasks in the project, and their share |

A task is open when `percent_complete` < 100. `REQUIRED` are the task fields without which the
scorer is not used for a project (A4 then keeps its calibrated table).
"""
from __future__ import annotations

from collections import Counter
from datetime import date
from typing import Any

PRIORITY = {"trivial": 0, "lowest": 0, "minor": 1, "low": 1, "major": 2, "medium": 2,
            "normal": 2, "critical": 3, "high": 3, "blocker": 4, "highest": 4, "urgent": 4}
NAMES = ("started", "in_review", "priority", "bug", "feature", "task", "age_days", "days_left",
         "since_status_days", "blocked_by_open", "blocks", "has_assignee", "assignee_load",
         "has_estimate", "release_open", "release_open_share")
REQUIRED = ("status", "type", "priority", "assignee", "created", "status_changed",
            "has_estimate")


def _day(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def has_required(project: dict[str, Any]) -> bool:
    tasks = project.get("tasks") or []
    return bool(tasks) and all(all(f in t for f in REQUIRED) for t in tasks) \
        and _day(project.get("deadline")) is not None


def task_features(project: dict[str, Any], today: date) -> dict[str, dict[str, float]]:
    """Features of every open task of the project, by task id."""
    tasks = project.get("tasks") or []
    open_tasks = {t["task_id"]: t for t in tasks if float(t.get("percent_complete", 0)) < 100}
    deadline = _day(project.get("deadline"))
    load = Counter(t.get("assignee") for t in open_tasks.values() if t.get("assignee"))
    blocks = Counter(d for t in open_tasks.values() for d in t.get("deps") or []
                     if d in {x["task_id"] for x in tasks})
    out = {}
    for tid, t in open_tasks.items():
        status = str(t.get("status") or "").lower()
        kind = str(t.get("type") or "").lower()
        created = _day(t.get("created")) or today
        changed = _day(t.get("status_changed")) or created
        assignee = t.get("assignee")
        out[tid] = {
            "started": float(float(t.get("percent_complete", 0)) > 0),
            "in_review": float(any(w in status for w in ("review", "resolved", "verif"))),
            "priority": float(PRIORITY.get(str(t.get("priority") or "").lower(), 2)),
            "bug": float("bug" in kind),
            "feature": float(any(w in kind for w in ("feature", "improvement", "story"))),
            "task": float("task" in kind),
            "age_days": float((today - created).days),
            "days_left": float((deadline - today).days) if deadline else 0.0,
            "since_status_days": float((today - changed).days),
            "blocked_by_open": float(sum(d in open_tasks for d in t.get("deps") or [])),
            "blocks": float(blocks.get(tid, 0)),
            "has_assignee": float(bool(assignee)),
            "assignee_load": float(load.get(assignee, 0)) if assignee else 0.0,
            "has_estimate": float(bool(t.get("has_estimate"))),
            "release_open": float(len(open_tasks)),
            "release_open_share": len(open_tasks) / len(tasks) if tasks else 0.0,
        }
    return out
