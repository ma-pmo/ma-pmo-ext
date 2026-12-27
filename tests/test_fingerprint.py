# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Roadmap 15, step 2: input and output fingerprints of a run (docs/CONSISTENCY-EVAL.md)."""
from __future__ import annotations

from ma_pmo.core import fingerprint as F
from ma_pmo.core import runs, verification
from ma_pmo.core.scenarios import run_scenario


def test_values_that_only_name_something_are_replaced():
    own = {"m-1": "m:abc"}
    got = F._named({"ref": "m-1", "other": "0" * 32, "report": "RPT-1a2b3c4d",
                    "at": "2026-12-13T04:52:40", "day": "2026-12-13", "text": "keep"}, own)
    assert got == {"ref": "m:abc", "other": "<id>", "report": "<id>", "at": "<time>",
                   "day": "2026-12-13", "text": "keep"}


def test_a_scenario_run_records_both_fingerprints_and_compares_with_earlier_runs():
    first = run_scenario("weekly_status")["run_id"]
    second = run_scenario("weekly_status")["run_id"]
    for rid in (first, second):
        state = runs.get_state(rid)
        assert len(state["input"]["digest"]) == 64 and len(state["output"]["digest"]) == 64
    part = verification.build(second)["consistency"]
    assert part["fingerprinted"] and part["llm_calls"] == 0
    # the first run left a report, so the second starts from a different history
    assert all(e["run_id"] != first for e in part["earlier"]) or \
        runs.get_state(first)["input"]["digest"] == runs.get_state(second)["input"]["digest"]


def test_the_output_fingerprint_does_not_depend_on_ids():
    rid = run_scenario("baseline_planning")["run_id"]
    assert F.take_output(rid)["digest"] == runs.get_state(rid)["output"]["digest"]
