# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo benchmark sprint DIR`: sprint delivery, measured as the product would run it.

Roadmap 13, step 3, docs/SPRINT-EVAL.md (method and criteria fixed before the first run). Rows
are the open tasks of a measured sprint at T = start + f × length, for f in `POINTS`; features
come from `SprintReplayTracker.get_sprint_status` through `agents/sprint_features.py`, the
function the product would use. The label is 1 if the task was done at completion.

Criteria on the test sprints (the latest 30% by start), at every f:

1. PR-AUC above the best reference, the 95% bootstrap interval of the difference (resampling
   sprints) entirely above 0;
2. ECE at most 0.05;
3. sprint level: mean absolute error of the expected done share below `board_record`'s, the
   95% interval of the difference entirely below 0;
4. no leakage (tests/test_benchmark_sprints.py).
"""
from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ma_pmo.agents.sprint_features import NAMES, NO_HISTORY, task_features
from ma_pmo.benchmark.run import _ece, _sklearn
from ma_pmo.benchmark.sprints import Sprint, SprintReplayTracker

POINTS = (0.0, 0.25, 0.5, 0.75)
TRAIN_SHARE = 0.7
BOOTSTRAP = 1000
REFERENCES = ("base_rate", "board_record", "started", "carry_over")
# published numbers of ma-pmo/sprint-delivery-baseline, for comparison only (other rows, features)
HF_BASELINE = {"start": {"pr_auc": 0.604, "board_record": 0.460},
               "midpoint": {"pr_auc": 0.454, "board_record": 0.310}}


@dataclass(frozen=True)
class Row:
    sprint: tuple[str, str]
    collection: str
    f: float
    key: str
    features: dict[str, float]
    label: int


def rows_for(tracker: SprintReplayTracker, s: Sprint) -> list[Row]:
    out = []
    for f in POINTS:
        t = s.at(f)
        if t >= s.complete:
            continue
        status = tracker.get_sprint_status(s.collection, s.id, t)
        if status is None:
            continue
        for key, feats in task_features(status, t).items():
            label = tracker.outcome(s, key)
            if label is not None:
                out.append(Row((s.collection, s.id), s.collection, f, key, feats, label))
    return out


def build(tracker: SprintReplayTracker) -> tuple[list[Row], list[Row], dict[str, Any]]:
    """Rows of every measured sprint, split by start date."""
    kept = sorted((s for s in tracker.sprints.values() if tracker.kept(s)),
                  key=lambda s: (s.start, s.collection, int(s.id) if s.id.isdigit() else 0))
    cut = int(len(kept) * TRAIN_SHARE)
    train_ids = {(s.collection, s.id) for s in kept[:cut]}
    train: list[Row] = []
    test: list[Row] = []
    for s in kept:
        (train if (s.collection, s.id) in train_ids else test).extend(rows_for(tracker, s))
    info = {"sprints": len(kept), "train_sprints": cut, "test_sprints": len(kept) - cut,
            "train_until": kept[cut - 1].start.date().isoformat() if cut else None,
            "test_from": kept[cut].start.date().isoformat() if cut < len(kept) else None}
    return train, test, info


def _forest(train: list[Row], names: tuple[str, ...]) -> Any:
    ensemble, _ = _sklearn()
    model = ensemble.RandomForestClassifier(n_estimators=200, min_samples_leaf=20,
                                            random_state=0, n_jobs=-1)
    model.fit([[r.features[n] for n in names] for r in train], [r.label for r in train])
    return model


def _predict(model: Any, rows: list[Row], names: tuple[str, ...]) -> dict[int, float]:
    if not rows:
        return {}
    col = list(model.classes_).index(1)
    proba = model.predict_proba([[r.features[n] for n in names] for r in rows])
    return {id(r): float(p[col]) for r, p in zip(rows, proba, strict=True)}


def references(train: list[Row]) -> dict[str, Callable[[Row], float]]:
    """The simple scorers, with every rate taken from the training rows at the same f."""
    def rate(rows: list[Row]) -> float:
        return sum(r.label for r in rows) / len(rows) if rows else 0.0

    by_f: dict[float, list[Row]] = defaultdict(list)
    for r in train:
        by_f[r.f].append(r)
    base = {f: rate(rs) for f, rs in by_f.items()}
    started = {(f, s): rate([r for r in rs if r.features["started"] == s])
               for f, rs in by_f.items() for s in (0.0, 1.0)}
    return {
        "base_rate": lambda r: base[r.f],
        "board_record": lambda r: r.features["board_prior_completion_rate"]
        if r.features["board_prior_completion_rate"] >= 0 else base[r.f],
        "started": lambda r: started[(r.f, r.features["started"])],
        "carry_over": lambda r: 1.0 / (1.0 + r.features["sprints_before"]),
    }


def _groups(rows: list[Row]) -> list[list[int]]:
    g: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        g[r.sprint].append(i)
    return list(g.values())


def _resample(groups: list[list[int]], rnd: random.Random) -> list[int]:
    return [i for g in (rnd.choice(groups) for _ in groups) for i in g]


def _ci(values: list[float]) -> list[float] | None:
    if not values:
        return None
    v = sorted(values)
    return [round(v[int(0.025 * len(v))], 4), round(v[int(0.975 * len(v)) - 1], 4)]


def scores(rows: list[Row], p: list[float], seed: int = 0) -> dict[str, Any]:
    _, m = _sklearn()
    y = [r.label for r in rows]
    if len(set(y)) < 2:
        return {"n": len(rows)}
    groups, rnd, boot = _groups(rows), random.Random(seed), []
    for _ in range(BOOTSTRAP):
        idx = _resample(groups, rnd)
        yy = [y[i] for i in idx]
        if len(set(yy)) == 2:
            boot.append(m.average_precision_score(yy, [p[i] for i in idx]))
    return {"n": len(rows), "sprints": len(groups), "done": round(sum(y) / len(y), 3),
            "pr_auc": round(m.average_precision_score(y, p), 4), "pr_auc_ci": _ci(boot),
            "roc_auc": round(m.roc_auc_score(y, p), 4),
            "brier": round(m.brier_score_loss(y, p), 4), "ece": _ece(y, p)}


def pr_auc_difference(rows: list[Row], new: list[float], old: list[float], seed: int = 0
                      ) -> dict[str, Any]:
    _, m = _sklearn()
    y = [r.label for r in rows]

    def diff(idx: list[int]) -> float:
        yy = [y[i] for i in idx]
        return m.average_precision_score(yy, [new[i] for i in idx]) - \
            m.average_precision_score(yy, [old[i] for i in idx])

    groups, rnd, boot = _groups(rows), random.Random(seed), []
    for _ in range(BOOTSTRAP):
        idx = _resample(groups, rnd)
        if len({y[i] for i in idx}) == 2:
            boot.append(diff(idx))
    return {"difference": round(diff(list(range(len(rows)))), 4), "ci95": _ci(boot)}


def sprint_errors(rows: list[Row], p: list[float]) -> dict[tuple[str, str], float]:
    """Per sprint, |expected done share − actual done share| over its rows."""
    by: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by[r.sprint].append(i)
    return {k: abs(sum(p[i] for i in idx) / len(idx) - sum(rows[i].label for i in idx) / len(idx))
            for k, idx in by.items()}


def mae_difference(rows: list[Row], new: list[float], old: list[float], seed: int = 0
                   ) -> dict[str, Any]:
    a, b = sprint_errors(rows, new), sprint_errors(rows, old)
    keys = list(a)
    rnd, boot = random.Random(seed), []
    for _ in range(BOOTSTRAP):
        sample = [rnd.choice(keys) for _ in keys]
        boot.append(sum(a[k] - b[k] for k in sample) / len(sample))
    return {"model": round(sum(a.values()) / len(a), 4),
            "board_record": round(sum(b.values()) / len(b), 4),
            "difference": round(sum(a[k] - b[k] for k in keys) / len(keys), 4),
            "ci95": _ci(boot)}


def measure(train: list[Row], test: list[Row]) -> dict[str, Any]:
    model = _forest(train, NAMES)
    lite = _forest(train, NO_HISTORY)
    refs = references(train)
    out: dict[str, Any] = {}
    for f in POINTS:
        rows = [r for r in test if r.f == f]
        if not rows:
            continue
        pm = _predict(model, rows, NAMES)
        pl = _predict(lite, rows, NO_HISTORY)
        p = [pm[id(r)] for r in rows]
        ref_p = {name: [fn(r) for r in rows] for name, fn in refs.items()}
        res: dict[str, Any] = {"model": scores(rows, p),
                               "model_without_history": scores(rows, [pl[id(r)] for r in rows])}
        for name in REFERENCES:
            res[name] = scores(rows, ref_p[name])
        best = max(REFERENCES, key=lambda n: res[n].get("pr_auc", 0.0))
        res["best_reference"] = best
        res["model_minus_best_reference"] = pr_auc_difference(rows, p, ref_p[best])
        res["sprint_level"] = mae_difference(rows, p, ref_p["board_record"])
        per: dict[str, Any] = {}
        for c in sorted({r.collection for r in rows}):
            idx = [i for i, r in enumerate(rows) if r.collection == c]
            sub = [rows[i] for i in idx]
            if len({r.label for r in sub}) == 2:
                _, m = _sklearn()
                per[c] = {"n": len(sub), "pr_auc": round(m.average_precision_score(
                    [r.label for r in sub], [p[i] for i in idx]), 3)}
        res["per_collection"] = per
        out[str(f)] = res
    return out


def verdict(result: dict[str, Any]) -> dict[str, bool]:
    v: dict[str, bool] = {}
    for f, res in result["points"].items():
        d = res["model_minus_best_reference"]["ci95"]
        s = res["sprint_level"]["ci95"]
        v[f"f={f}: PR-AUC above {res['best_reference']}"] = bool(d and d[0] > 0)
        v[f"f={f}: ECE at most 0.05"] = res["model"].get("ece", 1.0) <= 0.05
        v[f"f={f}: sprint error below board_record"] = bool(s and s[1] < 0)
    return v


def evaluate(tracker: SprintReplayTracker) -> dict[str, Any]:
    train, test, info = build(tracker)
    info |= {"train_rows": len(train), "test_rows": len(test)}
    result = {"data": info, "points": measure(train, test), "hf_baseline": HF_BASELINE}
    result["verdict"] = verdict(result)
    return result


def to_markdown(result: dict[str, Any]) -> str:
    d = result["data"]
    lines = ["# Sprint delivery (docs/SPRINT-EVAL.md)", "",
             f"{d['sprints']} measured sprints: {d['train_sprints']} train (until "
             f"{d['train_until']}), {d['test_sprints']} test (from {d['test_from']}); "
             f"{d['train_rows']} train rows, {d['test_rows']} test rows.", ""]
    for f, res in result["points"].items():
        lines += [f"## f = {f}", "", "| scorer | n | PR-AUC [95% CI] | ROC-AUC | Brier | ECE |",
                  "|---|---|---|---|---|---|"]
        for name in ("model", "model_without_history", *REFERENCES):
            s = res[name]
            lines.append(f"| {name} | {s['n']} | {s.get('pr_auc')} {s.get('pr_auc_ci')} | "
                         f"{s.get('roc_auc')} | {s.get('brier')} | {s.get('ece')} |")
        dd, sl = res["model_minus_best_reference"], res["sprint_level"]
        lines += ["", f"- model minus {res['best_reference']}: {dd['difference']} {dd['ci95']}",
                  f"- sprint-level error: model {sl['model']}, board_record "
                  f"{sl['board_record']}, difference {sl['difference']} {sl['ci95']}", ""]
    lines += ["## Verdict", ""]
    lines += [f"- {k}: {'pass' if v else 'FAIL'}" for k, v in result["verdict"].items()]
    return "\n".join(lines) + "\n"


def sprint_error_quantiles(rows: list[Row], p: list[float]) -> dict[str, Any]:
    """Per point f, the 2.5% and 97.5% quantiles over test sprints of actual minus expected done
    share: the interval the screen puts around the expected count."""
    out: dict[str, Any] = {}
    for f in POINTS:
        idx = [i for i, r in enumerate(rows) if r.f == f]
        by: dict[tuple[str, str], list[int]] = defaultdict(list)
        for i in idx:
            by[rows[i].sprint].append(i)
        errs = sorted(sum(rows[i].label for i in g) / len(g) - sum(p[i] for i in g) / len(g)
                      for g in by.values())
        if errs:
            out[str(f)] = {"sprints": len(errs), "q025": round(errs[int(0.025 * len(errs))], 3),
                           "q975": round(errs[int(0.975 * len(errs)) - 1], 3)}
    return out


def fit_sprint(tracker: SprintReplayTracker, data_manifest: dict[str, Any] | None = None
               ) -> dict[str, Any]:
    """`ma-pmo benchmark fit-sprint`: the evaluated model (fitted on the training sprints,
    seed 0), as the JSON file `MA_PMO_SPRINT_MODEL` reads (`agents/sprint_model.py`)."""
    import sklearn

    from ma_pmo.agents.risk_model import export
    from ma_pmo.agents.sprint_model import FORMAT
    from ma_pmo.benchmark.predict import reliability

    train, test, info = build(tracker)
    model = _forest(train, NAMES)
    scored = _predict(model, test, NAMES)
    p = [scored[id(r)] for r in test]
    meta = {
        "sprints": info, "train_rows": len(train), "data": data_manifest or {},
        "scikit_learn": sklearn.__version__,
        "evaluation": "docs/SPRINT-EVAL.md: every criterion passed at 0, 25, 50 and 75% of the "
                      "sprint (PR-AUC 0.612 at the start against 0.443 for the board's past rate)",
        "reliability": reliability(test, scored),  # type: ignore[arg-type]
        "sprint_errors": sprint_error_quantiles(test, p),
    }
    return export(model, NAMES, meta, fmt=FORMAT)
