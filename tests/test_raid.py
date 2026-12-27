# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""UI/UX phase 3: the RAID log, and actions tracked as commitments."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from ma_pmo.api.main import app
from ma_pmo.core import commitments, raid
from ma_pmo.core.config import get_settings
from ma_pmo.core.scenarios import run_scenario
from ma_pmo.core.scope import DEFAULT_SCOPE
from ma_pmo.db.models import RaidItem
from ma_pmo.db.session import get_session

client = TestClient(app)


@pytest.fixture(autouse=True)
def _demo_week(monkeypatch):
    monkeypatch.setattr(get_settings(), "report_as_of", "2026-02-16")
    yield
    with get_session() as s:
        s.execute(delete(RaidItem))


def test_the_log_lists_what_the_agents_found_without_storing_it():
    run_scenario("risk_escalation")
    found = {i["key"]: i for i in raid.items(DEFAULT_SCOPE)}
    assert "risk:PROJ-31" in found and found["risk:PROJ-31"]["kind"] == "risk"
    assert "blocked:T-3102" in found and found["blocked:T-3102"]["kind"] == "issue"
    assert "tolerance:PROJ-31:schedule" in found  # forecast past the deadline
    assert not any(i["stored"] for i in found.values())
    with get_session() as s:
        assert s.query(RaidItem).count() == 0


def test_an_action_is_a_commitment_and_closing_needs_a_resolution():
    run_scenario("risk_escalation")
    got = client.post("/raid/blocked:T-3102/actions",
                      json={"text": "unblock T-3102", "owner": "pm-31", "due": "2026-02-20"})
    assert got.status_code == 200
    action = commitments.get(got.json()["action"]["id"])
    assert action["kind"] == "action" and action["debtor"] == "pm-31"
    assert action["project_id"] == "PROJ-31"
    item = next(i for i in raid.items(DEFAULT_SCOPE) if i["key"] == "blocked:T-3102")
    assert item["stored"] and item["owner"] == "pm-31"
    assert [a["text"] for a in item["actions"]] == ["unblock T-3102"]
    assert client.post("/raid/blocked:T-3102/close", json={"resolution": " "}).status_code == 422
    assert client.post("/raid/blocked:T-3102/close",
                       json={"resolution": "done"}).json()["status"] == "closed"
    assert client.post("/raid/nope:1/close", json={"resolution": "x"}).status_code == 404


def test_people_write_assumptions_and_dependencies():
    made = client.post("/raid", json={"kind": "dependency", "title": "vendor API by March",
                                      "project_id": "PROJ-31"}).json()
    assert made["key"].startswith("manual:") and made["kind"] == "dependency"
    assert any(i["key"] == made["key"] for i in raid.items(DEFAULT_SCOPE))
    assert client.post("/raid", json={"kind": "rumour", "title": "x"}).status_code == 422
