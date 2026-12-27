# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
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


def export(model: Any, names: tuple[str, ...] = NAMES, meta: dict[str, Any] | None = None,
           fmt: str = FORMAT) -> dict[str, Any]:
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
    return {"format": fmt, "features": list(names), "meta": meta or {}, "trees": trees}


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


def contributions(model: dict[str, Any], features: dict[str, float]
                  ) -> tuple[float, dict[str, float]]:
    """Why the forest gave this probability: the root's slip rate (the bias) and, per feature,
    how much its splits moved the probability along each tree's path, averaged over the trees
    (Saabas's decomposition). Bias plus the contributions is `probability` exactly."""
    x = [features[n] for n in model["features"]]
    names = model["features"]
    bias, contrib = 0.0, dict.fromkeys(names, 0.0)
    for tree in model["trees"]:
        node = 0
        bias += tree["p"][0]
        while tree["left"][node] != -1:
            f = tree["feature"][node]
            nxt = tree["left"][node] if x[f] <= tree["threshold"][node] else tree["right"][node]
            contrib[names[f]] += tree["p"][nxt] - tree["p"][node]
            node = nxt
    n = len(model["trees"])
    return bias / n, {k: v / n for k, v in contrib.items()}


def measured(model: dict[str, Any], p: float) -> dict[str, Any] | None:
    """How often test issues scored like `p` actually slipped: the share in its tenth of the
    score and that share's 95% interval (`meta.reliability`, written by `fit-a4`). None for a
    model file without it, or a tenth no test issue fell in."""
    for b in model.get("meta", {}).get("reliability") or []:
        if b["lo"] <= p < b["hi"] or (b["hi"] >= 1.0 and p >= b["lo"]):
            return {"rate": b["rate"], "ci95": list(b["ci95"])} if b.get("n") else None
    return None


def _named(sig: ProjectSignals, feats: dict[str, Any]) -> list[str]:
    return [t for t in (*sig.blocked_tasks, *sig.stalled_tasks) if t in feats] or list(feats)


def assessment(sig: ProjectSignals, project: dict[str, Any], today: date | None = None,
               model: dict[str, Any] | None = None, top: int = 3) -> dict[str, Any] | None:
    """What the screens show for an alert the model scores: its probability (as
    `alert_probability`); how often test issues with the same scores slipped (`measured`, the
    mean over the tasks of their tenth's share) and its 95% interval, averaged the same way; and
    the `top` features that moved the score most over the tasks, with their mean values. None
    when the model is not used."""
    if model is None:
        path = configured()
        if not path:
            return None
        model = load(path)
    if not has_required(project):
        return None
    feats = task_features(project, today or date.today())
    named = _named(sig, feats)
    if not named:
        return None
    scores = [probability(model, feats[t]) for t in named]
    p = round(sum(scores) / len(scores), 2)
    found = [measured(model, x) for x in scores]
    rate = interval = None
    if all(found):
        rate = round(sum(f["rate"] for f in found if f) / len(found), 2)
        interval = [round(sum(f["ci95"][0] for f in found if f) / len(found), 3),
                    round(sum(f["ci95"][1] for f in found if f) / len(found), 3)]
    total = dict.fromkeys(model["features"], 0.0)
    for t in named:
        for k, v in contributions(model, feats[t])[1].items():
            total[k] += v / len(named)
    ranked = sorted(total, key=lambda k: abs(total[k]), reverse=True)[:top]
    return {"scorer": "model", "probability": p, "measured": rate, "interval": interval,
            "tasks": len(named),
            "reasons": [{"feature": k, "effect": round(total[k], 3),
                         "value": round(sum(feats[t][k] for t in named) / len(named), 1)}
                        for k in ranked]}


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
    named = _named(sig, feats)
    if not named:
        return None
    return round(sum(probability(model, feats[t]) for t in named) / len(named), 2)


# Risk of each alternative (roadmap 14, step 2, docs/ALT-RISK-EVAL.md). Only a moved deadline
# gets a number: it is the one alternative whose outcome the replay could check. A model fitted
# at one distance from the deadline (`fit-a4` without `--offsets`) never split on `days_left`,
# so it is not used for it.
REASONS = {
    "no_model": ("the learned scorer is off (MA_PMO_A4_MODEL)",
                 "학습된 점수기가 꺼져 있음(MA_PMO_A4_MODEL)",
                 "未启用学习得到的评分模型（MA_PMO_A4_MODEL）",
                 "学習済みのスコアモデルがオフ（MA_PMO_A4_MODEL）"),
    "one_offset": ("the model was fitted at one distance from the deadline, so a moved deadline "
                   "does not change its score (fit it with --offsets)",
                   "모델을 마감까지 한 거리에서만 맞춰 마감을 옮겨도 점수가 바뀌지 않음"
                   "(--offsets로 맞춰야 함)",
                   "模型只按一种距截止日期的时长拟合，因此改变截止日期不会改变评分"
                   "（请用 --offsets 拟合）",
                   "モデルは期限までの距離を1種類だけで学習しているため、期限を動かしても"
                   "スコアは変わらない（--offsetsで学習が必要）"),
    "missing_fields": ("the project's tasks lack fields the model reads",
                       "프로젝트 태스크에 모델이 읽는 필드가 없음",
                       "项目任务缺少模型所需的字段",
                       "プロジェクトのタスクにモデルが読む項目がない"),
    "no_open_tasks": ("no open tasks", "열린 태스크가 없음",
                      "没有未完成的任务", "未完了のタスクがない"),
    "not_checkable": ("not estimated: nothing in the evaluation data could check a number for "
                      "this kind of alternative",
                      "추정하지 않음: 평가 데이터에 이런 대안의 숫자를 확인할 근거가 없음",
                      "未估算：评估数据无法验证此类备选方案的数字",
                      "推定なし：この種の代替案の数値を評価データで確かめられない"),
}


def _mean_open(model: dict[str, Any], project: dict[str, Any], today: date) -> float | None:
    feats = task_features(project, today)
    if not feats:
        return None
    return round(sum(probability(model, f) for f in feats.values()) / len(feats), 2)


def alternative_risk(project: dict[str, Any], new_deadline: date | None,
                     today: date | None = None, model: dict[str, Any] | None = None
                     ) -> dict[str, Any]:
    """The mean chance that the project's open tasks are not done by the deadline: `now`, and
    `if_chosen` when the alternative moves the deadline to `new_deadline`. A missing number
    comes with `reason`, a key of REASONS."""
    from ma_pmo.core.i18n import tr

    def why(key: str, **got: Any) -> dict[str, Any]:
        return {"if_chosen": None, "reason": key, "why": tr(*REASONS[key]), **got}

    if model is None:
        path = configured()
        if not path:
            return why("no_model", now=None)
        model = load(path)
    if not has_required(project):
        return why("missing_fields", now=None)
    day = today or date.today()
    now = _mean_open(model, project, day)
    if now is None:
        return why("no_open_tasks", now=None)
    tasks = len(task_features(project, day))
    if new_deadline is None:
        return why("not_checkable", now=now, tasks=tasks)
    if not isinstance(model.get("meta", {}).get("as_of_days"), list):
        return why("one_offset", now=now, tasks=tasks)
    moved = {**project, "deadline": new_deadline.isoformat()}
    return {"now": now, "if_chosen": _mean_open(model, moved, day), "tasks": tasks,
            "new_deadline": new_deadline.isoformat(), "reason": None}
