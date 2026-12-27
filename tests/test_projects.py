# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""UI/UX phase 2: projects, milestones and what a late task does to the finish."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ma_pmo.api.main import app
from ma_pmo.core import projects
from ma_pmo.core.config import get_settings

client = TestClient(app)


@pytest.fixture(autouse=True)
def _demo_week(monkeypatch):
    monkeypatch.setattr(get_settings(), "report_as_of", "2026-02-16")


def test_float_comes_from_the_remaining_work():
    project = {"project_id": "X", "tasks": [
        {"task_id": "A", "effort": 80, "percent_complete": 100, "deps": []},  # done: 0 days
        {"task_id": "B", "effort": 80, "percent_complete": 50, "deps": ["A"]},  # 5 days left
        {"task_id": "C", "effort": 16, "percent_complete": 0, "deps": ["A"]},  # 2 days left
        {"task_id": "D", "effort": 8, "percent_complete": 0, "deps": ["B", "C"]}]}
    plan = projects._schedule(project)
    by = {t.task_id: t for t in plan.tasks}
    assert by["A"].duration == 0 and by["B"].duration == 5 and by["C"].duration == 2
    assert plan.project_duration == 6 and plan.critical_path == ["B", "D"]
    assert by["C"].slack == 3  # C can slip 3 days before D waits for it
    late = projects._schedule(project, {"C": 5})
    assert late.project_duration - plan.project_duration == 2  # 5 days late minus 3 of float


def test_the_detail_and_what_if_on_the_demo():
    got = client.get("/projects/PROJ-31").json()
    keys = [m["key"] for m in got["milestones"]]
    assert keys == ["planned_start", "planned_finish", "forecast_finish", "deadline"]
    assert next(m for m in got["milestones"] if m["key"] == "forecast_finish")["late"]
    assert {t["task_id"] for t in got["tasks"]} == {"T-3101", "T-3102"}
    late = client.get("/projects/PROJ-31/what-if", params={"task": "T-3101", "days": 5}).json()
    assert late["project_delay_days"] == 5 and late["past_deadline_days"] > 0
    assert late["finish_after"] > late["finish_before"]
    done = next(t["task_id"] for t in client.get("/projects/PROJ-14").json()["tasks"]
                if t["percent_complete"] >= 100)
    assert client.get("/projects/PROJ-14/what-if",
                      params={"task": done, "days": 5}).status_code == 422  # finished
    assert client.get("/projects/NOPE").status_code == 404
