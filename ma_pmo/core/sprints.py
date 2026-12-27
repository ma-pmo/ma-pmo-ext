# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The sprint forecast for a project page (roadmap 13, step 3, docs/SPRINT-EVAL.md).

Shown only when a model file is set (`MA_PMO_SPRINT_MODEL`) and the tracker can read sprints
(Jira, `get_active_sprint`). Otherwise the answer says why there is none, and the page shows
nothing. A tracker's answer is kept for `TTL` seconds, since one forecast takes several requests.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

TTL = 300.0
_cache: dict[str, tuple[float, dict[str, Any] | None]] = {}


def _active_sprint(tracker: Any, project_id: str) -> dict[str, Any] | None:
    hit = _cache.get(project_id)
    if hit and time.monotonic() - hit[0] < TTL:
        return hit[1]
    sprint = tracker.get_active_sprint(project_id)
    _cache[project_id] = (time.monotonic(), sprint)
    return sprint


def sprint_forecast(project_id: str, now: datetime | None = None) -> dict[str, Any]:
    from ma_pmo.agents import sprint_model
    from ma_pmo.integrations.registry import get_tracker, is_demo_only

    path = sprint_model.configured()
    if not path:
        return {"available": False, "reason": "no_model"}
    tracker = get_tracker()
    if is_demo_only() or not hasattr(tracker, "get_active_sprint"):
        return {"available": False, "reason": "tracker"}
    sprint = _active_sprint(tracker, project_id)
    if sprint is None:
        return {"available": False, "reason": "no_sprint"}
    got = sprint_model.forecast(sprint, now or datetime.now(UTC).replace(tzinfo=None),
                                sprint_model.load(path))
    if got is None:
        return {"available": False, "reason": "no_open_task"}
    return {"available": True, **got}
