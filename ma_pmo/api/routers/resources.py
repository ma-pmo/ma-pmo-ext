# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""GET /resources/load — each person's load by week, for the heatmap (core/resources.py)."""
from __future__ import annotations

from fastapi import APIRouter

from ma_pmo.core.scope import DEFAULT_SCOPE

router = APIRouter(tags=["resources"])


@router.get("/resources/load")
def resource_load(scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import resources

    return resources.load(scope)
