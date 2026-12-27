# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
from ma_pmo.eval import assessment_replay as R


def test_adapt_gives_the_agents_a_quarter_and_an_iso_week():
    status = {"plan_start": "2012-01-02", "period": "2012-05-17", "as_of": "2012-05-17",
              "projects": [{"project_id": "HADOOP 2.0", "tasks": []}]}
    got = R.adapt(status)
    assert got["plan_start"] == "2012-W01"
    assert got["period"] == "2012-Q2"
    assert [p["project_id"] for p in got["projects"]] == ["PROJ-X"]
    assert status["plan_start"] == "2012-01-02"  # the replay's status is not changed


def test_labels_are_two_sided():
    run = {"gate_pass": True, "in_report": False,
           "records": {k: {"judgments": {}, "patterns": {}} for k in ("gate", "report")}}
    slipped = {d["kind"]: d["right"] for d in R.labelled(run, ("C", "1"), True)}
    on_time = {d["kind"]: d["right"] for d in R.labelled(run, ("C", "1"), False)}
    assert slipped == {"gate": False, "report": False}
    assert on_time == {"gate": True, "report": True}


def test_aucs_and_brier():
    wrong = [True, False, True, False]
    assert R.roc_auc(wrong, [0.9, 0.1, 0.8, 0.2]) == 1.0
    assert R.roc_auc(wrong, [0.5] * 4) == 0.5
    assert R.pr_auc(wrong, [0.9, 0.1, 0.8, 0.2]) == 1.0
    assert R.pr_auc(wrong, [0.5] * 4) == 0.5
    assert R.roc_auc([False, False], [0.1, 0.2]) is None
    assert R.brier([(1.0, True), (0.0, False)]) == 0.0
    assert R.brier([(0.5, True), (0.5, False)]) == 0.25
