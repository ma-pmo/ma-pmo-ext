"""A4's learned slip scorer, off by default (roadmap 13, docs/PREDICT-EVAL.md).

`MA_PMO_A4_MODEL` points at a model file written by `ma-pmo benchmark fit-a4`: a random forest
on the tracker features of `risk_features.py`, stored as plain JSON (each tree's split feature,
threshold, children and leaf probability), so loading it needs neither pickle nor scikit-learn.

The evaluation passed four of its five criteria (PR-AUC 0.961, ECE 0.043, above A4's calibrated
table, no leakage) but found no review threshold with a release-level guarantee. So the model is
not A4's default, and when it is switched on **every alert it scores goes to a person**
(`human_gate_required`), whatever its confidence. A project whose tasks lack the fields the
model needs (`risk_features.REQUIRED`), or a model file that cannot be read, falls back to the
calibrated table, and the fallback is traced.
"""
from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from ma_pmo.agents.risk_features import NAMES, has_required, task_features
from ma_pmo.agents.risk_signals import ProjectSignals

FORMAT = "ma-pmo-a4-forest/1"


def export(model: Any, names: tuple[str, ...] = NAMES, meta: dict[str, Any] | None = None
           ) -> dict[str, Any]:
    """A fitted scikit-learn random forest as the JSON this module reads."""
    col = list(model.classes_).index(1)
    trees = []
    for est in model.estimators_:
        t = est.tree_
        values = t.value[:, 0, :]
        p = [round(float(v[col] / v.sum()), 5) if v.sum() else 0.0 for v in values]
        trees.append({"left": t.children_left.tolist(), "right": t.children_right.tolist(),
                      "feature": t.feature.tolist(),
                      "threshold": [round(float(x), 6) for x in t.threshold], "p": p})
    return {"format": FORMAT, "features": list(names), "meta": meta or {}, "trees": trees}


def probability(model: dict[str, Any], features: dict[str, float]) -> float:
    """The mean leaf probability of slipping over the trees."""
    x = [features[n] for n in model["features"]]
    total = 0.0
    for tree in model["trees"]:
        node = 0
        while tree["left"][node] != -1:
            node = tree["left"][node] if x[tree["feature"][node]] <= tree["threshold"][node] \
                else tree["right"][node]
        total += tree["p"][node]
    return total / len(model["trees"])


@lru_cache
def load(path: str) -> dict[str, Any]:
    model = json.loads(Path(path).read_text(encoding="utf-8"))
    if model.get("format") != FORMAT or list(model.get("features", [])) != list(NAMES):
        raise ValueError(f"not an A4 model file for these features ({FORMAT}): {path}")
    return model


def configured() -> str | None:
    from ma_pmo.core.config import get_settings

    return get_settings().a4_model or None


def alert_probability(sig: ProjectSignals, project: dict[str, Any], today: date | None = None,
                      model: dict[str, Any] | None = None) -> float | None:
    """The model's chance that the tasks the alert names slip (their mean), or over the
    project's open tasks when it names none; None when the model cannot be used here."""
    if model is None:
        path = configured()
        if not path:
            return None
        model = load(path)
    if not has_required(project):
        return None
    feats = task_features(project, today or date.today())
    named = [t for t in (*sig.blocked_tasks, *sig.stalled_tasks) if t in feats] or list(feats)
    if not named:
        return None
    return round(sum(probability(model, feats[t]) for t in named) / len(named), 2)
