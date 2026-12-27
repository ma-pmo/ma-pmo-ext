# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Roadmap 15, step 3: retry and undo for a failed step (docs/RECOVERY-EVAL.md)."""
from __future__ import annotations

import pytest
from sqlalchemy import func, select

from ma_pmo.agents.registry import WORKERS
from ma_pmo.core import recovery, runs, verification
from ma_pmo.core.config import get_settings
from ma_pmo.core.executor import resume_run
from ma_pmo.core.scenarios import run_scenario
from ma_pmo.db.models import AgentMessageRow, Approval, Risk
from ma_pmo.db.session import get_session


@pytest.fixture(autouse=True)
def _no_wait(monkeypatch):
    monkeypatch.setattr(get_settings(), "step_retry_wait_s", 0)


def _flaky(monkeypatch, agent: str, error: Exception, times: int) -> list[int]:
    """The agent does its work, then raises `error` on its first `times` attempts."""
    real, calls = WORKERS[agent].run, []

    def run(state):
        calls.append(1)
        out = real(state)
        if len(calls) <= times:
            raise error
        return out

    monkeypatch.setattr(WORKERS[agent], "run", run)
    return calls


def _risks() -> int:
    with get_session() as s:
        return s.scalar(select(func.count()).select_from(Risk))


def test_errors_are_sorted_into_transient_and_permanent():
    assert recovery.is_transient(TimeoutError()) and recovery.is_transient(ConnectionError())
    assert recovery.is_transient(runs.Transient("rate limited"))
    assert not recovery.is_transient(ValueError()) and not recovery.is_transient(KeyError())


def test_a_transient_failure_is_undone_and_retried(monkeypatch):
    start = _risks()
    run_scenario("risk_escalation")
    clean = _risks() - start
    before = _risks()
    calls = _flaky(monkeypatch, "A4", TimeoutError("tracker slow"), times=1)
    trace = run_scenario("risk_escalation")
    assert trace["status"] == "succeeded" and len(calls) == 2
    rid = trace["run_id"]
    a4 = next(s for s in runs.get_run(rid)["steps"] if s["agent"] == "A4")
    assert a4["attempts"] == 2 and a4["status"] == "succeeded"
    with get_session() as s:
        undone = s.scalars(select(AgentMessageRow).where(
            AgentMessageRow.run_id == rid, AgentMessageRow.dedupe_key.like("undone:%"))).all()
        assert undone  # the first attempt's messages stay in the log, marked undone
        assert not s.scalar(select(func.count()).select_from(Approval).where(
            Approval.message_id.in_([m.message_id for m in undone]),
            Approval.decision == "pending"))
    assert clean > 0 and _risks() - before == clean  # one attempt's risks, not two
    [rec] = recovery.recovered(rid)
    assert rec["kind"] == "recovery" and rec["outcome"]["chosen"] == recovery.RETRIED
    assert any(c["undone"]["kind"] == "risk" for c in rec["consequences"] if c.get("undone"))
    report = verification.build(rid)
    assert report["steps"]["recovered"] and not report["steps"]["attention"]


def test_a_permanent_failure_is_not_retried_and_a_failed_run_resumes(monkeypatch):
    calls = _flaky(monkeypatch, "A4", ValueError("bad data"), times=1)
    with pytest.raises(ValueError, match="bad data"):
        run_scenario("risk_escalation")
    assert len(calls) == 1
    rid = runs.list_runs("failed", 1)[0]["run_id"]
    [rec] = recovery.recovered(rid)
    assert rec["outcome"] == {"chosen": recovery.FAILED, "transient": False, "attempt": 1}
    with get_session() as s:  # nothing of the failed step is live
        live = s.scalars(select(AgentMessageRow.message_id).where(
            AgentMessageRow.run_id == rid, AgentMessageRow.sender == "A4",
            runs.live(AgentMessageRow.dedupe_key))).all()
    assert live == []
    done = resume_run(rid)  # the fault happened once: it is gone now
    assert runs.get_run(rid)["status"] == runs.SUCCEEDED and len(calls) == 2
    assert any(m["sender"] == "A4" for m in done["communications"])


def test_retries_stop_at_the_setting(monkeypatch):
    monkeypatch.setattr(get_settings(), "step_retries", 1)
    calls = _flaky(monkeypatch, "A4", ConnectionError("down"), times=99)
    with pytest.raises(ConnectionError):
        run_scenario("risk_escalation")
    assert len(calls) == 2
    rid = runs.list_runs("failed", 1)[0]["run_id"]
    assert [r["outcome"]["chosen"] for r in recovery.recovered(rid)] == [
        recovery.RETRIED, recovery.FAILED]
