# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""GET /cases: the approvals waiting, grouped into the problems behind them (core/cases.py)."""
from __future__ import annotations

from fastapi import APIRouter

from ma_pmo.core.scope import DEFAULT_SCOPE

router = APIRouter(tags=["cases"])


@router.get("/cases")
def list_cases(scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import cases

    return cases.build(scope)
