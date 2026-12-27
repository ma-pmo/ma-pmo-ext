# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""GET /projects, /projects/{id}, /projects/{id}/what-if — projects, milestones and the delay a
late task would cause (core/projects.py); GET /projects/{id}/sprint: the active sprint's
forecast (core/sprints.py)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ma_pmo.core.scope import DEFAULT_SCOPE

router = APIRouter(tags=["projects"])


@router.get("/projects")
def projects(scope: str = DEFAULT_SCOPE) -> list[dict]:
    from ma_pmo.core import projects as found

    return found.list_projects(scope)


@router.get("/projects/{project_id}")
def project(project_id: str, scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import projects as found

    got = found.detail(scope, project_id)
    if got is None:
        raise HTTPException(status_code=404, detail=f"project {project_id} not found")
    return got


@router.get("/projects/{project_id}/what-if")
def what_if(project_id: str, task: str, days: int = Query(5, ge=1, le=365),
            scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import projects as found

    try:
        got = found.what_if(scope, project_id, task, days)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    if got is None:
        raise HTTPException(status_code=404, detail=f"task {task} not found in {project_id}")
    return got


@router.get("/projects/{project_id}/sprint")
def sprint(project_id: str) -> dict:
    """Each open task's chance of being done when the sprint closes, and the expected done
    count with its interval; `available` is false, with a reason, when there is none."""
    from ma_pmo.core.sprints import sprint_forecast

    return sprint_forecast(project_id)
