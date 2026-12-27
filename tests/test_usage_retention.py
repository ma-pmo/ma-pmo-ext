# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Roadmap 18 step 3: usage per workspace and month, and retention of audit records."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from ma_pmo.api.auth import required_role
from ma_pmo.api.main import app
from ma_pmo.core import policy, retention, usage, workspace
from ma_pmo.db import workspaces
from ma_pmo.db.models import Communication, DecisionRecord, GuardrailCheck, LlmCall, Run
from ma_pmo.db.session import get_session

NOW = datetime(2026, 1, 20, 12, tzinfo=UTC)


@pytest.fixture()
def ws():
    name = f"use-{uuid.uuid4().hex[:6]}"
    workspaces.create(name, "Usage test")
    return name


def test_months_back_crosses_the_year():
    got = usage.months_back(3, NOW)
    assert [m for m, _, _ in got] == ["2025-11", "2025-12", "2026-01"]
    assert got[1][1] == datetime(2025, 12, 1, tzinfo=UTC) and got[1][2] == got[2][1]


def test_usage_per_workspace_and_month_keeps_spend_outside_runs_apart(ws):
    with workspace.use(ws), get_session() as s:
        s.add(Run(id=f"run-{ws}", kind="scenario", workflow="w", scope="P",
                  started_at=datetime(2026, 1, 5, tzinfo=UTC)))
        for when, cost, purpose in [(datetime(2025, 12, 3, tzinfo=UTC), 0.5, None),
                                    (datetime(2026, 1, 4, tzinfo=UTC), 1.25, None),
                                    (datetime(2026, 1, 6, tzinfo=UTC), None, None),
                                    (datetime(2026, 1, 7, tzinfo=UTC), 0.1, "dry_run")]:
            s.add(LlmCall(agent="A4", model="m", prompt_tokens=100, completion_tokens=20,
                          usd=cost, created_at=when, purpose=purpose))
    data = usage.report(2, NOW)
    row = next(r for r in data["workspaces"] if r["workspace"] == ws)
    dec, jan = row["months"]
    assert dec == {"month": "2025-12", "runs": 0, "calls": 1, "tokens": 120, "usd": 0.5,
                   "unpriced": 0, "usd_outside_runs": 0.0}
    assert jan["runs"] == 1 and jan["calls"] == 2 and jan["unpriced"] == 1
    assert jan["usd"] == 1.25 and jan["usd_outside_runs"] == 0.1
    assert row["total"]["usd"] == 1.75
    lines = usage.to_csv(data).splitlines()
    assert lines[0].startswith("workspace,month,runs")
    assert f"{ws},2026-01,1,2,240,1.250000,1,0.100000" in lines


def test_periods_are_validated_with_a_floor():
    assert retention.validate({"guardrail_checks": 365, "llm_calls": None}) == {
        "guardrail_checks": 365}
    for bad in ({"guardrail_checks": 30}, {"approvals": 400}, {"communications": "1y"},
                {"llm_calls": True}):
        with pytest.raises(ValueError):
            retention.validate(bad)


def test_apply_deletes_only_what_is_past_its_period_and_says_so(ws):
    old, new = NOW - timedelta(days=400), NOW - timedelta(days=10)
    with workspace.use(ws):
        with get_session() as s:
            for when in (old, new):
                s.add(GuardrailCheck(name="g", point="input", mode="observe", decision="allow",
                                     outcome="pass", created_at=when))
                s.add(Communication(event="e", channel="-", status="sent", created_at=when))
                s.add(LlmCall(agent="A4", model="m", created_at=when))
        assert retention.due(NOW)["guardrail_checks"]["rows"] == 0  # kept for ever by default
        policy.change({}, by="root", retention={"guardrail_checks": 365, "communications": 200})
        dry = retention.apply("root", dry_run=True, now=NOW)["kinds"]
        assert dry["guardrail_checks"]["rows"] == 1 and dry["communications"]["rows"] == 1
        assert dry["llm_calls"]["days"] is None
        with get_session() as s:
            assert s.scalar(select(func.count(GuardrailCheck.id))) == 2  # a dry run deletes nothing
        done = retention.apply("root", now=NOW)["kinds"]
        assert done["guardrail_checks"]["deleted"] == 1 and done["llm_calls"]["deleted"] == 0
        with get_session() as s:
            assert s.scalar(select(func.count(GuardrailCheck.id))) == 1
            assert s.scalar(select(func.count(LlmCall.id))) == 2  # no period: untouched
            kinds = set(s.scalars(select(DecisionRecord.kind)))
        assert {"policy", "retention"} <= kinds  # who set it, and what was deleted
        assert policy.current()["retention"] == {"guardrail_checks": 365, "communications": 200}


def test_the_api_reads_for_everyone_and_changes_for_admins_only():
    assert required_role("GET", "/retention") == "viewer"
    assert required_role("PUT", "/retention") == "admin"
    assert required_role("POST", "/retention/apply") == "admin"
    client = TestClient(app)
    got = client.get("/retention").json()
    assert got["min_days"] == retention.MIN_DAYS and set(got["periods"]) == set(retention.KINDS)
    assert client.put("/retention", json={"periods": {"guardrail_checks": 7}}).status_code == 400
    assert client.post("/retention/apply").json()["dry_run"] is True  # counting is the default
