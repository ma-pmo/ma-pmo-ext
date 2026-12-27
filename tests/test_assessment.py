# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Decision assessment: verdicts, the pattern table and its fallback (roadmap 14; not adopted)."""
from __future__ import annotations

from ma_pmo.core import assessment as A
from ma_pmo.eval.assessment import ece


def _consulted(*items):
    return [{"who": w, "role": r, "constraint": c, "verdict": v} for w, r, c, v in items]


def test_a_reviewer_challenges_when_any_of_its_verdicts_does():
    got = A.verdicts(_consulted(("A8", "dedicated", "gate.staffed", "VERIFIED"),
                                ("A8", "dedicated", "gate.no_open_high_risk", "CHALLENGE"),
                                ("A8", "dedicated", "alternative.add_capacity", "ALTERNATIVE"),
                                ("A6", "builder", "gate.staffed", "VERIFIED")))
    assert got == {("A8", "dedicated"): "CHALLENGE", ("A6", "builder"): "VERIFIED"}


def _decision(right, verdict, decision="pass"):
    reviews = {("A8", "dedicated"): verdict}
    return {"right": right, "judgments": A.judgment_keys("gate", "A6", decision, reviews),
            "patterns": A.pattern_keys("gate", decision, reviews)}


def test_combined_uses_the_pattern_then_falls_back():
    labelled = [_decision(False, "CHALLENGE") for _ in range(6)] + \
        [_decision(True, "VERIFIED") for _ in range(6)] + [_decision(True, "VERIFIED", "fail")]
    table = A.fit(labelled)
    got = A.combined(table, _decision(True, "CHALLENGE")["patterns"])
    assert got["level"] == "pattern" and got["confidence"] == round(1 / 8, 3)
    rare = A.combined(table, _decision(True, "VERIFIED", "fail")["patterns"])
    assert rare["level"] == "challenged" and rare["decisions"] == 7  # 1 < MIN_COUNT
    assert A.judged(table, "gate|A6|proposer|pass")["decisions"] == 12
    lo, hi = A.combined(table, _decision(True, "VERIFIED")["patterns"])["interval"]
    assert 0 < lo < hi <= 1


def test_ece_matches_a_hand_count():
    pairs = [(0.9, True)] * 9 + [(0.9, False)] + [(0.2, False)] * 4 + [(0.2, True)]
    # bin 9: 10 at 0.9, 90% right; bin 2: 5 at 0.2, 20% right: both exact
    assert abs(ece(pairs)) < 1e-9
    assert abs(ece([(0.5, True), (0.5, True)]) - 0.5) < 1e-9
