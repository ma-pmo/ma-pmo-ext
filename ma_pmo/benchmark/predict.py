# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo benchmark predict DIR`: A4's learned slip scorer, measured as the product would run it.

Roadmap 13, docs/PREDICT-EVAL.md (method and criteria fixed before the first run). The features
come from the project `ReplayTracker.get_portfolio_status` returns, through the function A4 uses
(`agents/risk_features.py`), so nothing here reads the issue history directly. Releases, labels
and the train/test split are the benchmark's (`run.rows_at`, `run.split`).

Criteria, 14 days before release, on the test releases:

1. PR-AUC at least 0.95;
2. ECE at most 0.05;
3. PR-AUC above A4's calibrated table, the 95% bootstrap interval of the difference (resampling
   releases) entirely above 0;
4. no leakage (tests/test_benchmark_replay.py: nothing after T changes the tracker's project or
   these features);
5. alerts committed without a person at the `HITL_RISK_ALPHA` = 0.15 threshold: mean error rate
   per test release at most 0.15. The threshold comes from `core/risk_control.threshold` on the
   last 20% of the training releases, scored by a forest fitted on the first 80%, so no release
   scores itself.

Round 2 (set before it ran) changes only the threshold: candidates at which 5%, 10%, …, 100% of
the fit split's issues would be alerted (no labels), tested with release-level Hoeffding bounds
and Bonferroni (`core/risk_control.release_threshold`), as `ma-pmo/release-slip-triage` does.
Criteria: a threshold is found and commits at least one test alert, and the committed alerts'
mean error rate per test release is at most 0.15; round 1's first four still pass.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from datetime import timedelta
from typing import Any

from ma_pmo.agents.risk_features import NAMES, task_features
from ma_pmo.benchmark.calibrate import KIND_OF_SCORE, fit
from ma_pmo.benchmark.replay import ReplayTracker, as_of, portfolio_id
from ma_pmo.benchmark.run import Row, _sklearn, informative, metrics, rows_at, split

ALPHA, DELTA = 0.15, 0.1
CAL_SHARE = 0.2  # the last share of the training releases that sets the review threshold
DIFF_BOOTSTRAP = 1000
SHARES = tuple(round(0.05 * i, 2) for i in range(1, 21))  # round 2: alerted shares of the fit split
NO_HISTORY = tuple(n for n in NAMES if n != "since_status_days")  # Linear, GitHub


def contract_rows(tracker: ReplayTracker, k: int) -> tuple[list[Row], int]:
    """The benchmark's rows, with features computed from the tracker's project instead of the
    issue history. Also returns how many labelled issues had no features (expected: 0)."""
    rows, missing = [], 0
    by_release: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for r in rows_at(tracker, k):
        by_release[r.release].append(r)
    for ref, rs in by_release.items():
        release = tracker.releases[ref]
        day = release.release_date - timedelta(days=k)
        status = tracker.get_portfolio_status(portfolio_id(release, k))
        feats = task_features(status["projects"][0], as_of(day).date()) \
            if status["projects"] else {}
        for r in rs:
            if r.key in feats:
                rows.append(Row(r.release, r.collection, r.release_date, r.key, feats[r.key],
                                r.a4, r.label))
            else:
                missing += 1
    return rows, missing


def _forest(train: list[Row], names: tuple[str, ...]) -> Any:
    ensemble, _ = _sklearn()
    model = ensemble.RandomForestClassifier(n_estimators=200, min_samples_leaf=20,
                                            random_state=0, n_jobs=-1)
    model.fit([[r.features[n] for n in names] for r in train], [r.label for r in train])
    return model


def _scores(model: Any, rows: list[Row], names: tuple[str, ...]) -> dict[int, float]:
    if not rows:
        return {}
    col = list(model.classes_).index(1)
    proba = model.predict_proba([[r.features[n] for n in names] for r in rows])
    return {id(r): float(p[col]) for r, p in zip(rows, proba, strict=True)}


def pr_auc_difference(rows: list[Row], a: dict[int, float], b: dict[int, float],
                      seed: int = 0) -> dict[str, Any]:
    """PR-AUC of b minus a, with a 95% bootstrap interval resampling releases."""
    _, m = _sklearn()
    groups: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for r in rows:
        groups[r.release].append(r)
    gs = list(groups.values())

    def diff(rs: list[Row]) -> float:
        y = [r.label for r in rs]
        return m.average_precision_score(y, [b[id(r)] for r in rs]) - \
            m.average_precision_score(y, [a[id(r)] for r in rs])

    rnd, boot = random.Random(seed), []
    for _ in range(DIFF_BOOTSTRAP):
        rs = [r for g in (rnd.choice(gs) for _ in gs) for r in g]
        if len({r.label for r in rs}) == 2:
            boot.append(diff(rs))
    boot.sort()
    return {"difference": round(diff(rows), 4),
            "ci95": [round(boot[int(0.025 * len(boot))], 4),
                     round(boot[int(0.975 * len(boot)) - 1], 4)]}


def risk_threshold(train: list[Row], names: tuple[str, ...] = NAMES) -> dict[str, Any]:
    """The review threshold at α = 0.15, set on the last 20% of the training releases by a
    forest fitted on the first 80%."""
    from ma_pmo.core.risk_control import Group, threshold

    dates = sorted({(r.release_date, r.release) for r in train})
    cut = int(len(dates) * (1 - CAL_SHARE))
    early = {ref for _, ref in dates[:cut]}
    fit_rows = [r for r in train if r.release in early]
    cal = [r for r in train if r.release not in early]
    scores = _scores(_forest(fit_rows, names), cal, names)
    by_value: dict[float, list[int]] = defaultdict(lambda: [0, 0])
    for r in cal:
        v = round(scores[id(r)], 4)
        by_value[v][0] += 1
        by_value[v][1] += 1 - r.label  # an alert on an issue that made it is wrong
    tau = threshold([Group(v, n, e) for v, (n, e) in by_value.items()], ALPHA, DELTA)
    return {"threshold": tau, "calibration_issues": len(cal),
            "calibration_releases": len(dates) - cut}


def _split_train(train: list[Row]) -> tuple[list[Row], list[Row]]:
    dates = sorted({(r.release_date, r.release) for r in train})
    early = {ref for _, ref in dates[:int(len(dates) * (1 - CAL_SHARE))]}
    return [r for r in train if r.release in early], [r for r in train if r.release not in early]


def candidates(fit_scores: list[float]) -> list[float]:
    """Round 2: the scores at which each of `SHARES` of the fit split would be alerted."""
    ranked = sorted(fit_scores, reverse=True)
    return [ranked[max(0, math.ceil(share * len(ranked)) - 1)] for share in SHARES]


def _by_release(rows: list[Row], scores: dict[int, float]) -> list[list[tuple[float, bool]]]:
    groups: dict[tuple[str, str], list[tuple[float, bool]]] = defaultdict(list)
    for r in rows:
        groups[r.release].append((scores[id(r)], r.label == 0))
    return list(groups.values())


def _intervals(rows: list[Row], scores: dict[int, float], tau: float,
               seed: int = 0) -> dict[str, list[float] | None]:
    """95% bootstrap intervals (resampling releases) of the committed share and the error rate
    per release."""
    groups = _by_release(rows, scores)
    rnd, shares, errors = random.Random(seed), [], []
    for _ in range(DIFF_BOOTSTRAP):
        pick = [rnd.choice(groups) for _ in groups]
        above = [[w for s, w in g if s >= tau] for g in pick]
        shares.append(sum(len(a) for a in above) / sum(len(g) for g in pick))
        rates = [sum(a) / len(a) for a in above if a]
        if rates:
            errors.append(sum(rates) / len(rates))

    def ci(v: list[float]) -> list[float] | None:
        v = sorted(v)
        return [round(v[int(0.025 * len(v))], 4), round(v[int(0.975 * len(v)) - 1], 4)] \
            if v else None
    return {"share_ci95": ci(shares), "error_per_release_ci95": ci(errors)}


def round2(train: list[Row], test: list[Row], forest: dict[int, float]) -> dict[str, Any]:
    """Round 2's threshold on the calibration releases, applied to the test releases."""
    from ma_pmo.core.risk_control import Group, release_threshold, threshold

    fit_rows, cal = _split_train(train)
    model = _forest(fit_rows, NAMES)
    cands = candidates(list(_scores(model, fit_rows, NAMES).values()))
    cal_scores = _scores(model, cal, NAMES)
    tau = release_threshold(cands, _by_release(cal, cal_scores), ALPHA, DELTA)
    chosen = SHARES[cands.index(tau)] if tau in cands else None
    result: dict[str, Any] = {"threshold": tau, "fit_share": chosen,
                              "candidates": [round(c, 4) for c in cands]}
    result |= committed_errors(test, forest, tau)
    result["share"] = round(result["committed"] / len(test), 4) if test else None
    result |= _intervals(test, forest, tau)
    # round 1's method on A4's calibrated table (fitted on the fit split), for comparison
    kinds = fit(fit_rows)
    groups = [Group(kinds[k]["rate"], sum(KIND_OF_SCORE[r.a4] == k for r in cal),
                    sum(KIND_OF_SCORE[r.a4] == k and r.label == 0 for r in cal)) for k in kinds]
    a4_tau = threshold(groups, ALPHA, DELTA)
    a4_scores = {id(r): kinds[KIND_OF_SCORE[r.a4]]["rate"] for r in test}
    result["a4_table"] = {"threshold": a4_tau} | committed_errors(test, a4_scores, a4_tau)
    return result


def committed_errors(rows: list[Row], scores: dict[int, float], tau: float) -> dict[str, Any]:
    """Alerts at or above τ, as committed without a person: their error rate per release."""
    per: dict[tuple[str, str], list[int]] = defaultdict(list)
    for r in rows:
        if scores[id(r)] >= tau:
            per[r.release].append(1 - r.label)
    n = sum(len(v) for v in per.values())
    return {"committed": n, "of": len(rows), "releases": len(per),
            "error_rate_per_release": round(sum(sum(v) / len(v) for v in per.values())
                                            / len(per), 4) if per else None,
            "error_rate_pooled": round(sum(sum(v) for v in per.values()) / n, 4) if n else None}


def measure(tracker: ReplayTracker, k: int) -> dict[str, Any]:
    rows, missing = contract_rows(tracker, k)
    train, test = split(rows)
    model = _forest(train, NAMES)
    forest = _scores(model, test, NAMES)
    kinds = fit(train)
    table = {id(r): kinds[KIND_OF_SCORE[r.a4]]["rate"] for r in test}
    no_hist = _scores(_forest(train, NO_HISTORY), test, NO_HISTORY)
    risk = risk_threshold(train)
    by_collection: dict[str, list[Row]] = defaultdict(list)
    for r in test:
        by_collection[r.collection].append(r)
    started = [r for r in test if r.features["started"]]
    return {
        "k": k, "missing_features": missing,
        "train": {"issues": len(train), "releases": len({r.release for r in train})},
        "test": {"issues": len(test), "releases": len({r.release for r in test})},
        "forest": metrics(test, lambda r: forest[id(r)]),
        "a4_table": metrics(test, lambda r: table[id(r)]),
        "forest_no_history": metrics(test, lambda r: no_hist[id(r)]),
        "versus_a4_table": pr_auc_difference(test, table, forest),
        "started": {"forest": metrics(started, lambda r: forest[id(r)]).get("pr_auc"),
                    "a4_table": metrics(started, lambda r: table[id(r)]).get("pr_auc"),
                    "issues": len(started)},
        "informative": metrics(informative(test), lambda r: forest[id(r)]).get("pr_auc"),
        "risk_control": risk | committed_errors(test, forest, risk["threshold"]),
        "round2": round2(train, test, forest),
        "per_collection": {
            c: {"issues": len(rs), "forest": metrics(rs, lambda r: forest[id(r)]).get("pr_auc"),
                "a4_table": metrics(rs, lambda r: table[id(r)]).get("pr_auc")}
            for c, rs in sorted(by_collection.items(), key=lambda kv: -len(kv[1]))
            if len(rs) >= 200},
        "importance": dict(sorted(((n, round(float(v), 4)) for n, v in
                                   zip(NAMES, model.feature_importances_, strict=True)),
                                  key=lambda kv: -kv[1])),
    }


def verdict(r: dict[str, Any]) -> dict[str, bool]:
    risk = r["risk_control"]["error_rate_per_release"]
    return {
        "pr_auc >= 0.95": r["forest"]["pr_auc"] >= 0.95,
        "ece <= 0.05": r["forest"]["ece"] <= 0.05,
        "beats A4 table (interval > 0)": r["versus_a4_table"]["ci95"][0] > 0,
        "no missing features": r["missing_features"] == 0,
        "committed alerts error <= 0.15 per release": risk is not None and risk <= ALPHA,
    }


def verdict2(r: dict[str, Any]) -> dict[str, bool]:
    r2, first = r["round2"], verdict(r)
    err = r2["error_rate_per_release"]
    return {
        "threshold found, an alert committed": r2["committed"] > 0,
        "committed alerts error <= 0.15 per release": err is not None and err <= ALPHA,
        "round 1's first four criteria": all(list(first.values())[:4]),
    }


def evaluate(tracker: ReplayTracker) -> dict[str, Any]:
    main = measure(tracker, 14)
    return {"k=14": main, "k=28": measure(tracker, 28), "verdict": verdict(main),
            "verdict_round2": verdict2(main)}


def to_markdown(result: dict[str, Any]) -> str:
    lines = ["# Prediction evaluation", ""]
    for key in ("k=14", "k=28"):
        r = result[key]
        lines += [f"## {r['k']} days before release: {r['test']['issues']} test issues, "
                  f"{r['test']['releases']} releases (trained on {r['train']['releases']})", "",
                  "| scorer | PR-AUC [95% CI] | ROC-AUC | Brier | ECE |", "|---|---|---|---|---|"]
        for name in ("forest", "forest_no_history", "a4_table"):
            v = r[name]
            lines.append(f"| {name} | {v['pr_auc']} {v['pr_auc_ci']} | {v['roc_auc']} | "
                         f"{v['brier']} | {v['ece']} |")
        d, rc = r["versus_a4_table"], r["risk_control"]
        lines += ["", f"forest − A4 table, PR-AUC: {d['difference']} {d['ci95']}",
                  f"started issues ({r['started']['issues']}): forest {r['started']['forest']}, "
                  f"A4 table {r['started']['a4_table']}",
                  f"risk control: τ = {rc['threshold']}, committed {rc['committed']} of "
                  f"{rc['of']} in {rc['releases']} releases, error per release "
                  f"{rc['error_rate_per_release']}, pooled {rc['error_rate_pooled']}",
                  f"missing features: {r['missing_features']}", ""]
    lines += ["## Round 2 threshold", ""]
    for key in ("k=14", "k=28"):
        r2 = result[key]["round2"]
        lines.append(f"- {key}: τ = {r2['threshold']} (fit share {r2['fit_share']}), committed "
                     f"{r2['committed']} of {r2['of']} ({r2['share']}, {r2['share_ci95']}) in "
                     f"{r2['releases']} releases, error per release "
                     f"{r2['error_rate_per_release']} {r2['error_per_release_ci95']}, pooled "
                     f"{r2['error_rate_pooled']}; A4 table: τ = {r2['a4_table']['threshold']}, "
                     f"committed {r2['a4_table']['committed']}, error per release "
                     f"{r2['a4_table']['error_rate_per_release']}")
    lines += ["", "## Verdict, round 1 (14 days)", ""]
    lines += [f"- {k}: {'pass' if v else 'FAIL'}" for k, v in result["verdict"].items()]
    lines += ["", "## Verdict, round 2 (14 days)", ""]
    lines += [f"- {k}: {'pass' if v else 'FAIL'}" for k, v in result["verdict_round2"].items()]
    return "\n".join(lines) + "\n"


def fit_a4(tracker: ReplayTracker, data_manifest: dict[str, Any] | None = None, k: int = 14,
           offsets: bool = False) -> dict[str, Any]:
    """`ma-pmo benchmark fit-a4`: the evaluated model (fitted on the training releases, seed 0),
    as the JSON file `MA_PMO_A4_MODEL` reads (`agents/risk_model.py`). With `offsets`, fitted on
    rows 7 to 42 days before each release, so a moved deadline changes the score
    (docs/ALT-RISK-EVAL.md); `as_of_days` is then the list of offsets."""
    import sklearn

    from ma_pmo.agents.risk_model import export

    as_of: int | list[int]
    if offsets:
        from ma_pmo.benchmark import alt_risk

        train, test, _, _ = alt_risk.pooled(tracker)
        as_of = list(alt_risk.OFFSETS)
    else:
        rows, _ = contract_rows(tracker, k)
        train, test = split(rows)
        as_of = k
    model = _forest(train, NAMES)
    meta = {
        "as_of_days": as_of, "train_releases": len({r.release for r in train}),
        "train_issues": len(train), "until": max(r.release_date for r in train).isoformat(),
        "data": data_manifest or {}, "scikit_learn": sklearn.__version__,
        "evaluation": "docs/PREDICT-EVAL.md: PR-AUC 0.961, ECE 0.043; no release-level review "
                      "threshold, so not A4's default and every scored alert goes to a person",
        "reliability": reliability(test, _scores(model, test, NAMES)),
    }
    if offsets:
        meta["alternatives"] = ("docs/ALT-RISK-EVAL.md: moved deadlines, ROC-AUC 0.83 and ECE "
                                "at most 0.033 against whether issues were done by the later date")
    return export(model, NAMES, meta)


def reliability(rows: list[Row], scores: dict[int, float], bins: int = 10
                ) -> list[dict[str, Any]]:
    """Per tenth of the score, how many test issues fell there and the share that slipped, with
    a 95% Wilson interval: the interval the screens show beside a score (roadmap 13, step 2)."""
    from ma_pmo.benchmark.calibrate import wilson

    out = []
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        inside = [r for r in rows if lo <= scores[id(r)] < hi or (i == bins - 1
                                                                   and scores[id(r)] >= hi)]
        k = sum(r.label for r in inside)
        ci = wilson(k, len(inside)) if inside else (0.0, 1.0)
        out.append({"lo": lo, "hi": hi, "n": len(inside),
                    "rate": round(k / len(inside), 3) if inside else None,
                    "ci95": [round(ci[0], 3), round(ci[1], 3)]})
    return out
