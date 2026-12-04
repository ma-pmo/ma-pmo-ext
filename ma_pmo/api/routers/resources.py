"""GET /resources/load — each person's load by week, for the heatmap (core/resources.py)."""
from __future__ import annotations

from fastapi import APIRouter

from ma_pmo.core.scope import DEFAULT_SCOPE

router = APIRouter(tags=["resources"])


@router.get("/resources/load")
def resource_load(scope: str = DEFAULT_SCOPE) -> dict:
    from ma_pmo.core import resources

    return resources.load(scope)
