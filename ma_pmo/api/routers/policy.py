# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Policy and the guardrail log (roadmap 10). Changing the policy needs `admin`.

GET /policy              : the policy in force, every guardrail with its point, mode and params
GET /policy/versions     : every version, newest first
PUT /policy              : a new version {guardrails: {name: {mode, params}}, note}
GET /guardrails          : recorded results (?name=, ?point=, ?decision=, ?outcome=, ?run=)
GET /tolerances          : the limits per level, and in force for ?project= (in ?portfolio=)
PUT /tolerances          : replace them {tolerances: {workspace, portfolios, projects}, note}
GET /evidence            : the evidence pack (?since=, ?until= as YYYY-MM-DD, ?format=json|md)
GET /stop                : the stop switch
PUT /stop                : set it {all, agents, notifiers, note}
"""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ma_pmo.api.auth import ANONYMOUS, CurrentPrincipal
from ma_pmo.core import guardrails, policy, tolerances

router = APIRouter(tags=["policy"])


class PolicyChange(BaseModel):
    guardrails: dict[str, dict[str, Any]]
    note: str = ""


@router.get("/policy")
def get_policy() -> dict:
    return policy.current()


@router.get("/policy/versions")
def policy_versions() -> list[dict]:
    return policy.versions()


@router.put("/policy")
def change_policy(body: PolicyChange, principal: CurrentPrincipal) -> dict:
    by = principal.subject if principal is not ANONYMOUS else "anonymous"
    try:
        return policy.change(body.guardrails, by=by, note=body.note)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


class ToleranceChange(BaseModel):
    tolerances: dict[str, Any]
    note: str = ""


@router.get("/tolerances")
def get_tolerances(project: str | None = None, portfolio: str | None = None) -> dict:
    return {"levels": tolerances.document(), "limits": list(tolerances.LIMITS),
            "effective": tolerances.effective(project, portfolio) if project or portfolio
            else None}


@router.put("/tolerances")
def change_tolerances(body: ToleranceChange, principal: CurrentPrincipal) -> dict:
    by = principal.subject if principal is not ANONYMOUS else "anonymous"
    try:
        return policy.change({}, by=by, note=body.note, tolerances=body.tolerances)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


class StopSwitch(BaseModel):
    all: bool = False  # pause notifications and commits; reads and dry runs go on
    agents: list[str] = []  # skip these agents' steps
    notifiers: list[str] = []  # do not use these notifiers
    note: str = ""


@router.get("/evidence")
def evidence_pack(since: date | None = None, until: date | None = None,
                  format: str = "json") -> Any:
    from fastapi.responses import PlainTextResponse

    from ma_pmo.core import evidence

    pack = evidence.build(since, until)
    if format == "md":
        name = f"evidence-{pack['period']['from']}-{pack['period']['to']}.md"
        return PlainTextResponse(evidence.to_markdown(pack), media_type="text/markdown",
                                 headers={"content-disposition": f'attachment; filename="{name}"'})
    return pack


@router.get("/stop")
def get_stop() -> dict:
    from ma_pmo.core import safety

    return {"all": False, "agents": [], "notifiers": [], **safety.stop()}


@router.put("/stop")
def set_stop(body: StopSwitch, principal: CurrentPrincipal) -> dict:
    by = principal.subject if principal is not ANONYMOUS else "anonymous"
    switch = {"all": body.all, "agents": body.agents, "notifiers": body.notifiers}
    return policy.change({}, by=by, note=body.note, stop=switch)["stop"]


@router.get("/guardrails")
def guardrail_log(name: str | None = None, point: str | None = None,
                  decision: str | None = None, outcome: str | None = None,
                  run: str | None = None, limit: int = Query(200, ge=1, le=1000)) -> list[dict]:
    return guardrails.log(name=name, point=point, decision=decision, outcome=outcome, run=run,
                          limit=limit)


class RetentionChange(BaseModel):
    periods: dict[str, int | None]  # {kind: days}; null keeps that kind for ever
    note: str = ""


@router.get("/retention")
def get_retention() -> dict:
    """How long this workspace keeps its audit records, and what applying it would delete now."""
    from ma_pmo.core import retention

    return {"periods": retention.periods(), "min_days": retention.MIN_DAYS,
            "kinds": list(retention.KINDS), "due": retention.due()}


@router.put("/retention")
def change_retention(body: RetentionChange, principal: CurrentPrincipal) -> dict:
    by = principal.subject if principal is not ANONYMOUS else "anonymous"
    try:
        policy.change({}, by=by, note=body.note, retention=body.periods)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return get_retention()


@router.post("/retention/apply")
def apply_retention(principal: CurrentPrincipal, dry_run: bool = True) -> dict:
    """Delete records past their period (dry_run=false), or only count them (the default)."""
    from ma_pmo.core import retention

    by = principal.subject if principal is not ANONYMOUS else "anonymous"
    return retention.apply(by, dry_run=dry_run)
