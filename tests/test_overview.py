# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""UI/UX phase 1: the overview says which projects need a PMO, and why."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ma_pmo.api.main import app
from ma_pmo.core import overview
from ma_pmo.core.config import get_settings
from ma_pmo.core.scenarios import run_scenario
from ma_pmo.core.scope import DEFAULT_SCOPE

client = TestClient(app)


@pytest.fixture(autouse=True)
def _demo_week(monkeypatch):
    monkeypatch.setattr(get_settings(), "report_as_of", "2026-02-16")


def test_the_health_score_is_the_weighted_sum_of_its_parts():
    got = overview.health(spi=0.85, slack=-3, severity="high", unstaffed_pct=20.0,
                          approvals=1, missed=1)
    points = {p["key"]: p["points"] for p in got["parts"]}
    assert points == {"schedule": 40, "risk": 30, "resources": 80, "decisions": 60}
    assert got["score"] == round(0.4 * 40 + 0.3 * 30 + 0.15 * 80 + 0.15 * 60) == 46
    assert got["band"] == "at_risk"
    assert overview.health(1.1, 5, None, 0.0, 0, 0) == {**overview.health(1.1, 5, None, 0.0, 0, 0),
                                                       "score": 100, "band": "healthy"}
    assert overview.band(80) == "healthy" and overview.band(79) == "watch"


def test_the_overview_lists_the_late_project_and_its_risk():
    run_scenario("risk_escalation")
    got = client.get("/overview", params={"scope": DEFAULT_SCOPE}).json()
    assert got["counts"]["projects"] == 3
    late = {item["project_id"] for item in got["attention"]["late"]}
    assert "PROJ-31" in late  # forecast past its deadline at the demo's as-of date
    assert any(r["project_id"] == "PROJ-31" for r in got["attention"]["risks"])
    worst = got["projects"][0]
    assert worst["project_id"] == "PROJ-31" and worst["health"]["band"] != "healthy"
    assert {p["key"] for p in worst["health"]["parts"]} == set(overview.WEIGHTS)
