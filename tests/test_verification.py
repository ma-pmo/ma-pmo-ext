# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Roadmap 15, step 1: one verification report per run (docs/VERIFY-EVAL.md)."""
from __future__ import annotations

from fastapi.testclient import TestClient

from ma_pmo.api.main import app
from ma_pmo.core import evidence, verification
from ma_pmo.core.scenarios import run_scenario
from ma_pmo.eval import verify

client = TestClient(app)


def test_a_run_gets_a_report_that_agrees_with_the_tables():
    rid = run_scenario("go_nogo_decision")["run_id"]
    report = verification.build(rid)
    assert report is not None and report["run"]["run_id"] == rid
    assert set(verification.PARTS) <= set(report)
    assert verify.said(report) == verify.direct(rid)
    assert report["evidence"]["cited"] > 0
    md = client.get(f"/runs/{rid}/verification", params={"format": "md"})
    assert md.status_code == 200 and md.text.startswith(f"# Verification: run {rid}")
    assert client.get("/runs/run-nope/verification").status_code == 404
    assert rid in {r["run_id"] for r in evidence.build()["runs"]}


def test_planted_faults_are_named_in_their_part():
    for fault, part in verify.FAULTS.items():
        rid = run_scenario("weekly_status")["run_id"]
        before = verification.build(rid)
        verify.plant(fault, rid)
        after = verification.build(rid)
        assert before is not None and after is not None
        assert not after["clean"]
        new = [a for a in after[part]["attention"] if a not in before[part]["attention"]]
        assert new and verify.MARK in new[0], fault
        for other in verification.PARTS:
            if other != part:
                assert after[other]["attention"] == before[other]["attention"], (fault, other)
