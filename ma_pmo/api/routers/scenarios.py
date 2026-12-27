# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Agent collaboration scenarios — demonstrating the paper's validity.

GET  /scenarios          : list available use cases
POST /scenarios/{id}/run : four-phase trace (plan -> execute -> complete -> insight)
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ma_pmo.api.auth import ANONYMOUS, CurrentPrincipal
from ma_pmo.core import duties
from ma_pmo.core.scenarios import list_scenarios, run_scenario, to_paper_markdown
from ma_pmo.core.scope import DEFAULT_SCOPE

router = APIRouter(tags=["scenarios"])


@router.get("/scenarios")
def get_scenarios() -> list[dict]:
    return list_scenarios()


@router.post("/scenarios/{scenario_id}/run")
def run(scenario_id: str, principal: CurrentPrincipal, scope: str = DEFAULT_SCOPE,
        format: str = "json", pause_on_gate: bool = False) -> dict:
    """Run a scenario. With format=markdown, also returns paper-ready Markdown.
    With pause_on_gate=true, the run waits at a gate until the approval is resolved."""
    try:
        with duties.requested_by(None if principal is ANONYMOUS else principal.subject):
            trace = run_scenario(scenario_id, scope, pause_on_gate=pause_on_gate)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    if format == "markdown" and trace["status"] == "succeeded":
        trace["paper_markdown"] = to_paper_markdown(trace)
    return trace
