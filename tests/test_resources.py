# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""UI/UX phase 4: each person's load by week, for the resource heatmap."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from ma_pmo.agents.resource import ResourceAgent
from ma_pmo.api.main import app
from ma_pmo.core import resources
from ma_pmo.core.scope import DEFAULT_SCOPE
from ma_pmo.db.models import Allocation, Portfolio, Project
from ma_pmo.db.session import get_session

client = TestClient(app)


@pytest.fixture(autouse=True)
def _cleanup():
    yield
    with get_session() as s:
        s.execute(delete(Allocation).where(Allocation.project_id == "OPS-1"))
        s.execute(delete(Project).where(Project.id == "OPS-1"))
        s.execute(delete(Portfolio).where(Portfolio.id == "PORTFOLIO#OPS"))


def _book_elsewhere(resource_id: str, week: str, hours: float) -> None:
    with get_session() as s:
        s.merge(Portfolio(id="PORTFOLIO#OPS", name="Ops", period="2026-Q1"))
        s.merge(Project(id="OPS-1", portfolio_id="PORTFOLIO#OPS", skill="data"))
        s.flush()
        s.add(Allocation(project_id="OPS-1", resource_id=resource_id, week=week, hours=hours))


def test_the_cells_add_up_to_what_a3_allocated():
    ResourceAgent().allocate_portfolio(DEFAULT_SCOPE)
    got = resources.load(DEFAULT_SCOPE)
    assert len(got["weeks"]) == 12
    with get_session() as s:
        ours = set(s.scalars(select(Project.id).where(Project.portfolio_id == DEFAULT_SCOPE)))
        planned = sum(a.hours for a in s.scalars(select(Allocation).where(
            Allocation.project_id.in_(ours), Allocation.week.in_(got["weeks"]))))
    assert sum(r["hours_here"] for r in got["resources"]) == pytest.approx(planned)
    # A3 fills only free hours, so this portfolio alone never goes past 100%
    assert all(c["pct"] <= 100 for r in got["resources"] for c in r["cells"])
    r01 = next(r for r in got["resources"] if r["id"] == "R-01")
    assert r01["cells"][0]["projects"] == {"PROJ-14": 40.0}
    assert r01["cells"][0]["pct"] == 100 and r01["cells"][0]["band"] == "full"


def test_another_portfolio_booked_after_a3_shows_as_over():
    ResourceAgent().allocate_portfolio(DEFAULT_SCOPE)
    week = resources.load(DEFAULT_SCOPE)["weeks"][2]
    _book_elsewhere("R-03", week, 12.0)
    r03 = next(r for r in client.get("/resources/load").json()["resources"] if r["id"] == "R-03")
    cell = next(c for c in r03["cells"] if c["week"] == week)
    assert cell["other"] == 12.0 and cell["other_projects"] == {"OPS-1": 12.0}
    assert "OPS-1" not in cell["projects"]
    assert cell["pct"] == round((32 + 12) / 32 * 100) and cell["band"] == "over"
    assert r03["weeks_over"] == 1


@pytest.mark.parametrize("pct, band", [(0, "free"), (1, "light"), (49, "light"), (50, "busy"),
                                       (89, "busy"), (90, "full"), (100, "full"),
                                       (101, "over")])
def test_bands(pct, band):
    assert resources.band(pct) == band
