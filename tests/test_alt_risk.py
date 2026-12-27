# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
from datetime import date

from ma_pmo.agents import risk_model
from ma_pmo.agents.risk_features import NAMES
from ma_pmo.benchmark import alt_risk as R


def test_roc_auc():
    assert R.roc_auc([1, 0, 1, 0], [0.9, 0.1, 0.8, 0.2]) == 1.0
    assert R.roc_auc([1, 0, 1, 0], [0.5] * 4) == 0.5
    assert R.roc_auc([0, 0], [0.1, 0.2]) is None


def test_a_moved_deadline_changes_only_days_left():
    f = {"days_left": 14.0, "started": 1.0, "age_days": 30.0}
    assert R._moved(f, 7) == {"days_left": 21.0, "started": 1.0, "age_days": 30.0}
    assert f["days_left"] == 14.0
    assert all(R.K + d <= max(R.OFFSETS) for d in R.MOVES)  # inside the fitted range


def _model(offsets):
    i = NAMES.index("days_left")  # one tree: fewer than 20 days left -> 0.8, else 0.4
    tree = {"feature": [i, -2, -2], "threshold": [20.0, 0, 0], "left": [1, -1, -1],
            "right": [2, -1, -1], "p": [0.0, 0.8, 0.4]}
    return {"format": risk_model.FORMAT, "features": list(NAMES),
            "meta": {"as_of_days": offsets}, "trees": [tree]}


def _project():
    task = {"task_id": "T-1", "percent_complete": 50, "status": "In Progress", "type": "Bug",
            "priority": "Major", "assignee": "a", "created": "2026-01-01",
            "status_changed": "2026-01-05", "has_estimate": True, "deps": []}
    return {"project_id": "P", "deadline": "2026-02-10", "tasks": [task]}


def test_a_moved_deadline_gets_a_number_only_from_a_multi_offset_model():
    today = date(2026, 2, 1)
    got = risk_model.alternative_risk(_project(), date(2026, 3, 1), today=today,
                                      model=_model([7, 14, 21, 28, 42]))
    assert (got["now"], got["if_chosen"], got["reason"]) == (0.8, 0.4, None)
    one = risk_model.alternative_risk(_project(), date(2026, 3, 1), today=today, model=_model(14))
    assert (one["now"], one["if_chosen"], one["reason"]) == (0.8, None, "one_offset")


def test_other_alternatives_and_missing_fields_say_why():
    today = date(2026, 2, 1)
    other = risk_model.alternative_risk(_project(), None, today=today, model=_model([7, 42]))
    assert (other["now"], other["if_chosen"], other["reason"]) == (0.8, None, "not_checkable")
    bare = {"project_id": "P", "deadline": "2026-02-10",
            "tasks": [{"task_id": "T-1", "percent_complete": 0}]}
    assert risk_model.alternative_risk(bare, date(2026, 3, 1), today=today,
                                       model=_model([7, 42]))["reason"] == "missing_fields"
    assert risk_model.alternative_risk(_project(), date(2026, 3, 1))["reason"] == "no_model"
