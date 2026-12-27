# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Approvals grouped by the problem behind them, and closing the repeats of an answered one."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ma_pmo.api.main import app
from ma_pmo.core import commitments, hitl, protocol, runs
from ma_pmo.core.config import get_settings
from ma_pmo.core.scenarios import run_scenario
from ma_pmo.core.schemas.message import AgentMessage, Intent, MessagePayload
from ma_pmo.core.scope import DEFAULT_SCOPE
from ma_pmo.db.models import Approval, Run
from ma_pmo.db.session import get_session

client = TestClient(app)


@pytest.fixture(autouse=True)
def _demo_week(monkeypatch):
    monkeypatch.setattr(get_settings(), "report_as_of", "2026-02-16")


def _ask(schema: str, project: str = "PROJ-31", **data) -> int:
    """Publish a gated message and return the approval it queued."""
    sender = {"risk_alert.v1": "A4", "gate_review.v1": "A6"}[schema]
    if schema == "risk_alert.v1":
        data = {"signal": "slack", "severity": "high", "lead_time_days": 3,
                "mitigation": "re-plan", "rationale": "float is shrinking", **data}
    else:
        data = {"gate": "G3-execution", "decision": "conditional",
                "checklist": [{"criterion": "SPI ≥ 0.8", "passed": True, "note": ""}],
                "conditions": ["No blocked tasks"], **data}
    msg = protocol.publish(AgentMessage(
        sender=sender, receiver="A1", intent=Intent.PROPOSE,
        task_ref=f"{DEFAULT_SCOPE}/{project}",
        payload=MessagePayload(schema=schema, data={"project_id": project, **data}),
        confidence=0.9, human_gate_required=True))
    return next(p["approval_id"] for p in hitl.list_pending()
                if p["message_id"] == msg.message_id)


def _state(approval_id: int) -> tuple[str, str | None]:
    with get_session() as s:
        row = s.get(Approval, approval_id)
        return row.decision, row.rationale


def _change(approval_id: int, **values) -> None:
    with get_session() as s:
        row = s.get(Approval, approval_id)
        for k, v in values.items():
            setattr(row, k, v)


def _case(project: str) -> dict:
    got = client.get("/cases", params={"scope": DEFAULT_SCOPE}).json()
    return next(c for c in got["cases"] if c["project_id"] == project)


def test_repeated_requests_are_one_question_answered_by_the_newest():
    _ask("gate_review.v1")
    newest = _ask("gate_review.v1")
    risk = _ask("risk_alert.v1")
    case = _case("PROJ-31")
    gate = next(q for q in case["questions"] if q["subject"] == "PROJ-31/G3-execution")
    assert gate["approval_id"] == newest and gate["repeats"] >= 1
    assert any(q["kind"] == "risk" and q["approval_id"] == risk for q in case["questions"])
    assert case["waiting"] == sum(1 + q["repeats"] for q in case["questions"])
    assert case["questions"][0]["kind"] == "gate"  # what decides the project comes first


def test_the_case_says_who_is_for_and_who_is_against():
    run_scenario("risk_escalation")  # A4 rates PROJ-31 high, so a gate for it is disputed
    _ask("gate_review.v1")
    case = _case("PROJ-31")
    assert [v["agent"] for v in case["split"]["for"]] == ["A6"]
    assert "A4" in [v["agent"] for v in case["split"]["against"]]
    schedule = next(f for f in case["findings"] if f["kind"] == "schedule")
    assert schedule["slack_days"] < 0
    assert {"task_id": "T-3102", "for": ["T-3101"]} in schedule["waiting_tasks"]


def test_answering_closes_the_repeats_and_creates_the_commitment_once():
    before = len(commitments.list_open(state=commitments.ACTIVE))
    old, other = _ask("gate_review.v1", "PROJ-14"), _ask("risk_alert.v1", "PROJ-14")
    newest = _ask("gate_review.v1", "PROJ-14")
    got = client.post(f"/approvals/{newest}", json={
        "approver": "demo-approver@example.com", "decision": "approve",
        "rationale": "the block is being lifted", "close_repeats": True}).json()
    assert old in got["closed_repeats"] and other not in got["closed_repeats"]
    assert _state(old) == ("superseded", f"same question as approval {newest}")
    assert _state(other)[0] == "pending"  # another question
    after = len(commitments.list_open(state=commitments.ACTIVE))
    assert after - before == len(got["commitments"]) == 1


def test_without_the_flag_the_repeats_stay():
    old, newest = _ask("gate_review.v1"), _ask("gate_review.v1")
    got = hitl.resolve(newest, approver="demo-approver@example.com", decision="reject",
                       rationale="not yet")
    assert "closed_repeats" not in got and _state(old)[0] == "pending"


def test_a_repeat_with_more_at_stake_is_left_for_a_person():
    challenged, critical = _ask("risk_alert.v1"), _ask("risk_alert.v1", severity="critical")
    exception, plain = _ask("risk_alert.v1"), _ask("risk_alert.v1")
    _change(challenged, reason={"kind": "review_pending", "challenges": ["m1"], "missing": []})
    _change(exception, reason={"kind": "exception", "breaches": []})
    first = hitl.resolve(_ask("risk_alert.v1"), approver="pmo", decision="approve",
                         close_repeats=True)
    assert plain in first["closed_repeats"]
    assert {_state(i)[0] for i in (challenged, critical, exception)} == {"pending"}
    # a reason answers the reviewer's challenge, but not the other two
    second = hitl.resolve(_ask("risk_alert.v1"), approver="pmo", decision="approve",
                          rationale="seen and accepted", close_repeats=True)
    assert challenged in second["closed_repeats"]
    assert {_state(i)[0] for i in (critical, exception)} == {"pending"}


def test_a_request_a_paused_run_waits_on_is_its_own_question():
    waits = _ask("risk_alert.v1", "PROJ-22")
    with get_session() as s:
        s.add(Run(id="run-paused-case", kind="scenario", workflow="risk_escalation",
                  scope=DEFAULT_SCOPE,
                  status=runs.WAITING))
    _change(waits, run_id="run-paused-case")
    newest = _ask("risk_alert.v1", "PROJ-22")
    risks = [q for q in _case("PROJ-22")["questions"] if q["kind"] == "risk"]
    assert {q["approval_id"] for q in risks} >= {waits, newest}
    got = hitl.resolve(newest, approver="pmo", decision="approve", close_repeats=True)
    assert waits not in got["closed_repeats"] and _state(waits)[0] == "pending"


def test_a_reminder_tells_the_debtor_and_changes_nothing(monkeypatch):
    sent = []
    monkeypatch.setattr("ma_pmo.integrations.dispatch.emit_later", sent.extend)
    c = commitments.create(kind="action", debtor="pm-31@example.com", creditor="boss@example.com",
                           by="boss@example.com", consequent="Send the recovery plan",
                           project_id="PROJ-31")  # a reminder needs no due date
    got = client.post(f"/commitments/{c['id']}/remind", json={"by": "boss@example.com"})
    assert got.status_code == 200 and got.json()["state"] == c["state"]
    assert [e.type.value for e in sent] == ["commitment.reminder"]
    assert "pm-31@example.com" in sent[0].title
    commitments.apply(c["id"], "discharge", by="pm-31@example.com")
    assert client.post(f"/commitments/{c['id']}/remind",
                       json={"by": "boss@example.com"}).status_code in (400, 409, 422)


def test_a_question_says_when_it_needs_two_people():
    _change(_ask("risk_alert.v1"), reason={"kind": "exception", "breaches": []})
    _ask("gate_review.v1")
    needs = {q["kind"]: q["two_people"] for q in _case("PROJ-31")["questions"]}
    assert needs == {"risk": True, "gate": False}
