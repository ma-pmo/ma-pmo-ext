# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""HITL approval queue — GET pending items · POST approve/reject (§8)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ma_pmo.api.auth import ANONYMOUS, CurrentPrincipal
from ma_pmo.core import hitl

router = APIRouter(tags=["approvals"])


class ApprovalDecision(BaseModel):
    # ignored when auth is on: the authenticated user is recorded instead
    approver: str = ""
    decision: str  # approve | reject
    # why: required to reject, and to approve a decision a reviewer challenged
    rationale: str | None = None
    # approve only: conditions the approver attaches ({text, due, debtor}), and alternatives
    # offered for this decision that they adopt (message ids); both become commitments
    conditions: list[dict] | None = None
    adopt: list[str] | None = None
    # also close the earlier requests that asked the same question (GET /cases counts them)
    close_repeats: bool = False


@router.get("/approvals")
def list_approvals() -> list[dict]:
    return hitl.list_pending()


@router.post("/approvals/{approval_id}")
def resolve_approval(approval_id: int, body: ApprovalDecision, principal: CurrentPrincipal) -> dict:
    # With auth on, a caller cannot sign a decision in someone else's name.
    approver = principal.subject if principal is not ANONYMOUS else (body.approver or "anonymous")
    try:
        return hitl.resolve(approval_id, approver=approver, decision=body.decision,
                             rationale=body.rationale, conditions=body.conditions,
                             adopt=body.adopt, close_repeats=body.close_repeats)
    except PermissionError as e:  # someone else is Accountable for this decision
        raise HTTPException(status_code=403, detail=str(e)) from e
    except KeyError as e:  # also an approval in another workspace
        raise HTTPException(status_code=404, detail=str(e.args[0])) from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
