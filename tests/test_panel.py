# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The assessment panel (roadmap 14, step 3; docs/PANEL-EVAL.md): one decision on one panel, no
confidence of its own."""
from __future__ import annotations

from ma_pmo.core import assessment as A
from ma_pmo.core.i18n import use_lang
from ma_pmo.core.schemas.payloads.report_v2 import AlternativeFact, ApprovalFact
from ma_pmo.eval.panel import _confidences
from ma_pmo.reports.render import _held

MESSAGES = {
    "m-gate": {"confidence": 0.8, "evidence": [],
               "payload": {"schema": "gate_review.v1", "data": {"decision": "pass"}}},
    "m-chal": {"confidence": 0.9, "evidence": [{"kind": "message", "ref": "m-risk"},
                                               {"kind": "tracker", "ref": "PROJ-1",
                                                "field": "deadline"}],
               "payload": {"data": {"verdict": "CHALLENGE"}}},
    "m-alt": {"confidence": 0.9, "evidence": [],
              "payload": {"data": {"verdict": "ALTERNATIVE", "alternative": {
                  "kind": "move_deadline", "summary": "move to 2027-W14",
                  "risk": {"now": 0.72, "if_chosen": 0.69, "reason": None}}}}},
}


def _record(**over):
    rec = {
        "id": "DEC-1", "kind": "gate", "subject": "P/PROJ-1/G2", "title": "gate G2",
        "status": "proposed", "message_id": "m-gate", "outcome": {},
        "drivers": [{"kind": "message", "ref": "m-gone"}],
        "decision_makers": [{"who": "A6", "role": "proposer"}],
        "consulted": [
            {"who": "A8", "role": "dedicated", "constraint": "gate.no_open_high_risk",
             "verdict": "CHALLENGE", "message_id": "m-chal"},
            {"who": "A6", "role": "builder", "constraint": "gate.staffed",
             "verdict": "VERIFIED", "message_id": None},
            {"who": "A8", "role": "dedicated", "constraint": "alternative.move_deadline",
             "verdict": "ALTERNATIVE", "message_id": "m-alt"},
        ],
        "consequences": ["not checked: gate.budget"],
    }
    return rec | over


def _fake(monkeypatch, found=("m-gate", "m-chal", "m-alt", "m-risk")):
    monkeypatch.setattr(A, "_messages", lambda ids: {i: MESSAGES.get(i, {"evidence": []})
                                                     for i in ids if i in found})


def test_the_panel_puts_the_parts_together(monkeypatch):
    _fake(monkeypatch)
    got = A.panel(_record())
    assert [(j["agent"], j["role"], j["verdict"]) for j in got["judgments"]] == [
        ("A6", "proposer", "pass"), ("A8", "dedicated", "CHALLENGE"),
        ("A6", "builder", "VERIFIED")]
    assert got["conflict"] == {"any": True, "constraints": ["gate.no_open_high_risk"]}
    assert got["alternatives"] == [{"agent": "A8", "constraint": "alternative.move_deadline",
                                    "kind": "move_deadline", "summary": "move to 2027-W14",
                                    "risk": {"now": 0.72, "if_chosen": 0.69, "reason": None}}]
    assert got["not_checked"] == ["gate.budget"]
    # the decision cites a message that is gone; a review cites one that exists and a field
    assert got["evidence_found"] == {"found": 1, "missing": 1, "not_looked_up": 1}


def test_the_panel_shows_no_confidence_but_the_alternatives_risk(monkeypatch):
    _fake(monkeypatch)
    got = A.panel(_record())
    assert _confidences(got) == 0
    assert got["no_confidence"]["reason"] == "not_adopted"
    assert _confidences({"judgments": [{"calibrated": {"confidence": 0.4}}]}) == 2


def test_a_person_decision_without_reviews(monkeypatch):
    _fake(monkeypatch)
    got = A.panel(_record(kind="budget", message_id=None, consulted=[], consequences=[],
                          drivers=[], status="accepted",
                          outcome={"chosen": "approve", "justification": "fits"},
                          decision_makers=[{"who": "kim", "role": "decider"}]))
    assert got["judgments"] == [] and got["conflict"]["any"] is False
    assert got["people"] == [{"who": "kim", "role": "decider", "chosen": "approve",
                              "justification": "fits"}]


def _approval(**over):
    base = {"id": "approval.3", "approval_id": 3, "task_ref": "P/PROJ-1", "sender": "A6",
            "requested_at": "2026-12-13T00:00:00", "held_by_review": True,
            "challenged": ["gate.no_open_high_risk"],
            "alternatives": [AlternativeFact(kind="move_deadline", summary="move to 2027-W14",
                                             risk_now=0.72, risk_if_chosen=0.69),
                             AlternativeFact(kind="add_capacity", summary="add 12 h",
                                             risk_now=0.72)]}
    return ApprovalFact(**(base | over))


def test_the_report_line_says_what_review_found():
    with use_lang("en"):
        line = _held(_approval())
    assert line == ("held by review; challenged: gate.no_open_high_risk; alternative: move to "
                    "2027-W14 (slip risk 72% now, 69% if chosen); alternative: add 12 h (slip "
                    "risk 72% now, not estimated if chosen)")
    with use_lang("ko"):
        assert _held(_approval(held_by_review=False)) == "승인 필요"
