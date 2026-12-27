# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""GET /overview — which projects need a PMO's attention, and why (core/overview.py)."""
from __future__ import annotations

from fastapi import APIRouter

from ma_pmo.core.scope import DEFAULT_SCOPE

router = APIRouter(tags=["overview"])


@router.get("/overview")
def overview(scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import overview as summary

    return summary.build(scope)
