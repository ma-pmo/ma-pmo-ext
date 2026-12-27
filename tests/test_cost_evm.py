# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""CPI and EAC from logged hours (roadmap 13, step 4; agents/evm.py, cost)."""
from __future__ import annotations

from fastapi.testclient import TestClient

from ma_pmo.agents.evm import cost
from ma_pmo.api.main import app


def _project(*tasks):
    return {"tasks": [{"task_id": f"T{i}", "effort": e, "percent_complete": pc, "actual_hours": h}
                      for i, (e, pc, h) in enumerate(tasks)]}


def test_cpi_eac_vac_tcpi_follow_the_textbook_formulas():
    got = cost(_project((80, 100, 92), (120, 60, 85), (100, 10, 15)))
    # EV = 80 + 72 + 10 = 162, AC = 192, BAC = 300
    assert got["computed"] and (got["bac"], got["ev"], got["ac"]) == (300, 162, 192)
    assert got["cpi"] == round(162 / 192, 3)
    assert got["eac"] == round(300 / (162 / 192), 1) == 355.6
    assert got["eac_as_planned"] == 192 + 300 - 162
    assert got["vac"] == round(300 - 300 / (162 / 192), 1)
    assert got["tcpi"] == round((300 - 162) / (300 - 192), 3)


def test_not_computed_when_a_started_task_has_no_logged_hours():
    got = cost(_project((100, 40, 38), (140, 5, None), (50, 0, None)))
    assert not got["computed"] and got["reason"] == "started_without_actuals"
    assert got["missing"] == ["T1"]  # T2 has not started: no hours needed
    assert cost(_project((10, 50, None)))["reason"] == "no_actuals"
    assert cost(_project((10, 0, 0)))["reason"] == "no_actuals"


def test_tcpi_is_none_past_the_budget():
    got = cost(_project((100, 50, 120)))
    assert got["computed"] and got["tcpi"] is None and got["vac"] < 0


def test_the_demo_project_page_carries_its_cost():
    body = TestClient(app).get("/projects/PROJ-14?scope=PORTFOLIO%232026-Q1").json()
    assert body["cost"]["computed"] and body["cost"]["cpi"] == 0.844
    body = TestClient(app).get("/projects/PROJ-31?scope=PORTFOLIO%232026-Q1").json()
    assert body["cost"]["missing"] == ["T-3102"]
