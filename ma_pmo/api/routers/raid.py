# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""RAID log (core/raid.py): risks, assumptions, issues and dependencies, and their actions.

GET  /raid                    : every item of the portfolio, found by the agents or written
POST /raid                    : write one (any of the four kinds)
POST /raid/{key}/actions      : an action on it: a commitment the owner owes, by a due date
POST /raid/{key}/close        : close it with a resolution
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ma_pmo.api.auth import ANONYMOUS, CurrentPrincipal
from ma_pmo.core.scope import DEFAULT_SCOPE

router = APIRouter(tags=["raid"])


class NewItem(BaseModel):
    kind: str
    title: str
    project_id: str = ""
    detail: str = ""
    owner: str = ""
    by: str = ""  # ignored when auth is on


class Action(BaseModel):
    text: str
    owner: str
    due: str | None = None
    by: str = ""


class Closing(BaseModel):
    resolution: str
    by: str = ""


def _by(principal: object, given: str) -> str:
    if principal is ANONYMOUS:
        return given or "anonymous"
    return str(getattr(principal, "subject", ""))


@router.get("/raid")
def list_items(scope: str = DEFAULT_SCOPE, status: str | None = None) -> list[dict]:
    from ma_pmo.core import raid

    return raid.items(scope, status)


@router.post("/raid")
def add_item(body: NewItem, principal: CurrentPrincipal) -> dict:
    from ma_pmo.core import raid

    try:
        return raid.add(kind=body.kind, title=body.title, project_id=body.project_id,
                        detail=body.detail, owner=body.owner, by=_by(principal, body.by))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/raid/{key}/actions")
def add_action(key: str, body: Action, principal: CurrentPrincipal,
               scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import raid

    try:
        return raid.act(key, scope, text=body.text, owner=body.owner, due=body.due,
                        by=_by(principal, body.by))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"RAID item {key} not found") from e
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/raid/{key}/close")
def close_item(key: str, body: Closing, principal: CurrentPrincipal,
               scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import raid

    try:
        return raid.close(key, scope, resolution=body.resolution, by=_by(principal, body.by))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"RAID item {key} not found") from e
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
