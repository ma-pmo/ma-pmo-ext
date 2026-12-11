"""A4's learned slip scorer behind MA_PMO_A4_MODEL (roadmap 13, docs/PREDICT-EVAL.md)."""
from __future__ import annotations

import copy
import json
import random

import pytest

from ma_pmo.agents import risk_model
from ma_pmo.agents.risk import RiskAgent
from ma_pmo.agents.risk_features import NAMES
from ma_pmo.core.config import get_settings
from ma_pmo.integrations.registry import get_tracker

SCOPE = "PORTFOLIO#2026-Q1"


def _leaf_model(p: float) -> dict:
    return {"format": risk_model.FORMAT, "features": list(NAMES), "meta": {},
            "trees": [{"left": [-1], "right": [-1], "feature": [-2], "threshold": [-2.0],
                       "p": [p]}]}


class _WithFields:
    """The demo tracker, with the task fields a tracker like Jira now supplies."""

    def __init__(self) -> None:
        self.inner = get_tracker()

    def get_portfolio_status(self, scope: str) -> dict:
        status = copy.deepcopy(self.inner.get_portfolio_status(scope))
        for project in status["projects"]:
            project.setdefault("deadline", "2026-03-31")
            for t in project["tasks"]:
                t.update(status="in progress", type="task", priority="major", assignee="u1",
                         created="2026-01-05", status_changed="2026-02-01", has_estimate=True)
        return status

    def __getattr__(self, name: str):
        return getattr(self.inner, name)


def _messages(tracker=None) -> list[dict]:
    return RiskAgent(tracker).run({"task_ref": SCOPE})["messages"]


def test_the_exported_forest_scores_like_scikit_learn():
    ensemble = pytest.importorskip("sklearn.ensemble")
    rnd = random.Random(0)
    x = [[rnd.random() * 30 for _ in NAMES] for _ in range(400)]
    y = [int(row[0] + rnd.random() * 10 > 20) for row in x]
    model = ensemble.RandomForestClassifier(n_estimators=10, min_samples_leaf=5,
                                            random_state=0).fit(x, y)
    exported = json.loads(json.dumps(risk_model.export(model)))
    expected = model.predict_proba(x[:50])[:, 1]
    for row, want in zip(x[:50], expected, strict=True):
        got = risk_model.probability(exported, dict(zip(NAMES, row, strict=True)))
        assert abs(got - want) < 1e-4


def test_off_by_default_and_a4_keeps_its_table():
    assert get_settings().a4_model == "" and risk_model.configured() is None
    # even with the fields, A4 reports its calibrated table and its usual gates
    assert [(m["confidence"], m["human_gate_required"]) for m in _messages(_WithFields())] == \
        [(m["confidence"], m["human_gate_required"]) for m in _messages()]


def test_switched_on_every_scored_alert_goes_to_a_person(tmp_path, monkeypatch):
    path = tmp_path / "a4.json"
    path.write_text(json.dumps(_leaf_model(0.97)))
    monkeypatch.setattr(get_settings(), "a4_model", str(path))
    risk_model.load.cache_clear()
    scored = _messages(_WithFields())
    assert scored and all(m["confidence"] == 0.97 and m["human_gate_required"] for m in scored)
    # the demo tracker gives no such fields: the calibrated table, and the usual gates
    table = _messages()
    assert all(m["confidence"] != 0.97 for m in table)
    assert not all(m["human_gate_required"] for m in table)


def test_an_unreadable_model_falls_back(tmp_path, monkeypatch):
    path = tmp_path / "a4.json"
    path.write_text(json.dumps({"format": "something else"}))
    monkeypatch.setattr(get_settings(), "a4_model", str(path))
    risk_model.load.cache_clear()
    assert [m["confidence"] for m in _messages(_WithFields())] == \
        [m["confidence"] for m in _messages()]
