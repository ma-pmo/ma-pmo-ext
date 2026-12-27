# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The sprint forecast in the product (roadmap 13, step 3, docs/SPRINT-EVAL.md): Jira's active
sprint, the model file, and GET /projects/{id}/sprint."""
from __future__ import annotations

import json
from datetime import datetime

import httpx
from fastapi.testclient import TestClient

from ma_pmo.agents import sprint_model
from ma_pmo.agents.sprint_features import NAMES
from ma_pmo.api.main import app
from ma_pmo.core import sprints as core_sprints
from ma_pmo.core.config import get_settings
from ma_pmo.integrations import registry
from ma_pmo.integrations.jira import JiraTracker, utc

NOW = datetime(2026, 12, 8, 9)  # halfway through the sprint below


def _issue(key, cat, *, points=None, closed=(), resolved=None):
    return {"key": key, "fields": {
        "status": {"name": "In Progress" if cat == "indeterminate" else "To Do",
                   "statusCategory": {"key": cat}},
        "issuetype": {"name": "Story"}, "priority": {"name": "Medium"},
        "assignee": {"accountId": "acc-1"}, "created": "2026-11-20T10:00:00.000+0000",
        "statuscategorychangedate": "2026-12-02T10:00:00.000+0000",
        "closedSprints": [{"id": s} for s in closed], "customfield_10016": points,
        "resolutiondate": resolved}}


AGILE = {
    "/rest/agile/1.0/board": {"values": [{"id": 7}], "isLast": True},
    "active": {"values": [{"id": 42, "name": "Sprint 12", "startDate": "2026-12-01T09:00:00.000Z",
                           "endDate": "2026-12-15T09:00:00.000Z"}], "isLast": True},
    "closed": {"values": [
        {"id": 40, "completeDate": "2026-11-17T09:00:00.000Z"},
        {"id": 41, "completeDate": "2026-12-01T08:00:00.000Z"}], "isLast": True},
    "/rest/agile/1.0/sprint/42/issue": {"issues": [
        _issue("PAY-1", "done"), _issue("PAY-2", "indeterminate", points=3, closed=[41]),
        _issue("PAY-3", "new", points=5)], "total": 3},
    "/rest/agile/1.0/sprint/41/issue": {"issues": [
        _issue("PAY-2", "indeterminate"),
        _issue("PAY-0", "done", resolved="2026-11-30T12:00:00.000+0000")], "total": 2},
    "/rest/agile/1.0/sprint/40/issue": {"issues": [
        _issue("PAY-9", "done", resolved="2026-11-16T12:00:00.000+0000")], "total": 1},
}


def _jira() -> JiraTracker:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/board/7/sprint"):
            return httpx.Response(200, json=AGILE[request.url.params["state"]])
        return httpx.Response(200, json=AGILE[path])

    return JiraTracker("https://acme.atlassian.net", "e", "t", ["PAY"],
                       story_points_field="customfield_10016",
                       client=httpx.Client(transport=httpx.MockTransport(handler)))


def _leaf_model(p: float) -> dict:
    return {"format": sprint_model.FORMAT, "features": list(NAMES),
            "meta": {"sprint_errors": {"0.5": {"sprints": 10, "q025": -0.3, "q975": 0.2}},
                     "reliability": [{"lo": i / 10, "hi": (i + 1) / 10, "n": 5, "rate": 0.4,
                                      "ci95": [0.3, 0.5]} for i in range(10)]},
            "trees": [{"left": [-1], "right": [-1], "feature": [-2], "threshold": [-2.0],
                       "p": [p]}]}


def test_jira_times_become_naive_utc():
    assert utc("2026-12-01T09:00:00.000Z") == datetime(2026, 12, 1, 9)
    assert utc("2026-12-01T19:00:00.000+1000") == datetime(2026, 12, 1, 9)
    assert utc(None) is None and utc("soon") is None


def test_jira_reads_the_active_sprint_in_the_benchmark_shape():
    got = _jira().get_active_sprint("PAY")
    assert got is not None
    assert got["sprint"] == {"id": "42", "name": "Sprint 12", "board": "7",
                             "start": "2026-12-01T09:00:00", "end": "2026-12-15T09:00:00",
                             "board_history": [0.5, 1.0]}  # newest first, as the benchmark
    tasks = {t["task_id"]: t for t in got["tasks"]}
    assert [tasks[k]["percent_complete"] for k in ("PAY-1", "PAY-2", "PAY-3")] == [100, 50, 0]
    assert tasks["PAY-2"]["sprints_before"] == 1 and tasks["PAY-2"]["story_points"] == 3.0
    assert tasks["PAY-3"]["status_changed"] == "2026-12-02" and tasks["PAY-3"]["type"] == "story"
    assert _jira().get_active_sprint("OTHER") is None


def test_the_forecast_adds_done_tasks_to_the_open_tasks_chances():
    sprint = _jira().get_active_sprint("PAY")
    got = sprint_model.forecast(sprint, NOW, _leaf_model(0.6))
    assert got is not None
    assert (got["total"], got["done"], got["open"]) == (3, 1, 2)
    assert got["elapsed_share"] == 0.5 and got["expected_done"] == 2.2
    assert got["interval"] == [1.6, 2.6]  # 1 + (0.6 - 0.3) * 2, 1 + (0.6 + 0.2) * 2
    assert got["tasks"][0]["measured"] == {"rate": 0.4, "ci95": [0.3, 0.5]}
    assert len(got["tasks"][0]["reasons"]) == 3


def test_the_endpoint_says_why_there_is_no_forecast(tmp_path, monkeypatch):
    client = TestClient(app)
    assert client.get("/projects/PAY/sprint").json() == {"available": False,
                                                         "reason": "no_model"}
    path = tmp_path / "sprint.json"
    path.write_text(json.dumps(_leaf_model(0.6)))
    monkeypatch.setattr(get_settings(), "sprint_model", str(path))
    sprint_model.load.cache_clear()
    core_sprints._cache.clear()
    # the demo tracker has no sprints
    assert client.get("/projects/PAY/sprint").json()["reason"] == "tracker"
    monkeypatch.setattr(registry, "get_tracker", lambda settings=None: _jira())
    body = client.get("/projects/PAY/sprint").json()
    assert body["available"] and body["sprint"]["name"] == "Sprint 12" and body["open"] == 2
    assert client.get("/projects/OTHER/sprint").json()["reason"] == "no_sprint"
    core_sprints._cache.clear()
