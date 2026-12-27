# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo benchmark causal DIR`: how much does clearing a blocker, starting a task or assigning
it change the chance that it slips?

Question, method and criteria were set before any estimate (docs/CAUSAL-EVAL.md). For each
treatment at T (14 days before release): blocked by an open issue, not started, unassigned:

- AIPW with 5-fold cross-fitting (folds by release, so one release's issues are never on both
  sides), histogram gradient boosting for the propensity and for each arm's outcome;
- propensities clipped to [0.01, 0.99]; issues outside [0.05, 0.95] left out of the estimate;
- a 95% interval from the influence function, clustered by release;
- checks: overlap, balance (weighted standardized mean differences), a placebo (the treatment
  shuffled within each release), leave-one-organisation-out stability, and precision.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Callable
from typing import Any

from ma_pmo.benchmark.replay import ReplayTracker
from ma_pmo.benchmark.run import Row, _sklearn, rows_at

K = 14
FOLDS = 5
CLIP, TRIM = (0.01, 0.99), (0.05, 0.95)
COVARIATES = ("priority", "bug", "feature", "task", "age_days", "blocks", "has_estimate",
              "release_open", "release_open_share")
TREATMENTS: dict[str, Callable[[dict[str, float]], int]] = {
    "blocked": lambda f: int(f["blocked_by_open"] > 0),
    "not_started": lambda f: int(f["started"] == 0),
    "unassigned": lambda f: int(f["has_assignee"] == 0),
}
# criteria, fixed before any estimate
MIN_OVERLAP, MAX_SMD, MAX_PLACEBO = 0.90, 0.1, 0.01


def design(rows: list[Row]) -> tuple[list[list[float]], list[str]]:
    """The adjustment set per row: the covariates and the organisation, one-hot."""
    orgs = sorted({r.collection for r in rows})
    names = [*COVARIATES, *(f"org={o}" for o in orgs)]
    x = [[r.features[c] for c in COVARIATES] + [float(r.collection == o) for o in orgs]
         for r in rows]
    return x, names


def _folds(rows: list[Row], k: int = FOLDS) -> list[int]:
    releases = sorted({r.release for r in rows})
    rng = random.Random(0)
    rng.shuffle(releases)
    fold = {rel: i % k for i, rel in enumerate(releases)}
    return [fold[r.release] for r in rows]


def aipw(x: list[list[float]], t: list[int], y: list[int], clusters: list[Any],
         folds: list[int]) -> dict[str, Any]:
    """Average effect of t on y (difference in probability), with the checks' raw material."""
    import numpy as np

    ensemble, _ = _sklearn()
    model = ensemble.HistGradientBoostingClassifier
    xa, ta, ya = np.asarray(x, dtype=float), np.asarray(t), np.asarray(y, dtype=float)
    n = len(ya)
    e, m1, m0 = np.zeros(n), np.zeros(n), np.zeros(n)
    for f in sorted(set(folds)):
        test = np.asarray(folds) == f
        train = ~test
        e[test] = model(random_state=0).fit(xa[train], ta[train]).predict_proba(xa[test])[:, 1]
        for arm, out in ((1, m1), (0, m0)):
            mask = train & (ta == arm)
            if ya[mask].min() == ya[mask].max():  # one class only: its rate is the prediction
                out[test] = ya[mask].mean()
            else:
                out[test] = model(random_state=0).fit(xa[mask], ya[mask]).predict_proba(
                    xa[test])[:, 1]
    e = np.clip(e, *CLIP)
    keep = (e >= TRIM[0]) & (e <= TRIM[1])
    psi = m1 - m0 + ta * (ya - m1) / e - (1 - ta) * (ya - m0) / (1 - e)
    est = float(psi[keep].mean())
    by: dict[Any, float] = defaultdict(float)
    for c, v, k in zip(clusters, psi - est, keep, strict=True):
        if k:
            by[c] += float(v)
    kept = int(keep.sum())
    se = math.sqrt(sum(s * s for s in by.values())) / kept if kept else float("nan")
    w = np.where(ta == 1, 1 / e, 1 / (1 - e))
    smd = []
    for j in range(xa.shape[1]):
        col, k1, k0 = xa[:, j], keep & (ta == 1), keep & (ta == 0)
        if not k1.any() or not k0.any():
            smd.append(float("inf"))
            continue
        mean1 = np.average(col[k1], weights=w[k1])
        mean0 = np.average(col[k0], weights=w[k0])
        sd = math.sqrt((col[k1].var() + col[k0].var()) / 2)
        smd.append(0.0 if sd == 0 else float(abs(mean1 - mean0) / sd))
    treated = ta == 1
    naive = float(ya[treated].mean() - ya[~treated].mean()) if treated.any() and (
        ~treated).any() else float("nan")
    return {"estimate": est, "ci95": [est - 1.96 * se, est + 1.96 * se], "se": se,
            "n": n, "treated": int(treated.sum()), "kept": kept, "overlap": kept / n,
            "smd": smd, "naive": naive}


def _shuffled(t: list[int], clusters: list[Any], seed: int = 0) -> list[int]:
    """The treatment shuffled within each cluster (a placebo with the same share per release)."""
    rng = random.Random(seed)
    by: dict[Any, list[int]] = defaultdict(list)
    for i, c in enumerate(clusters):
        by[c].append(i)
    out = list(t)
    for idx in by.values():
        values = [t[i] for i in idx]
        rng.shuffle(values)
        for i, v in zip(idx, values, strict=True):
            out[i] = v
    return out


def treatment(rows: list[Row], name: str) -> dict[str, Any]:
    x, names = design(rows)
    t = [TREATMENTS[name](r.features) for r in rows]
    y = [r.label for r in rows]
    clusters = [r.release for r in rows]
    folds = _folds(rows)
    main = aipw(x, t, y, clusters, folds)
    placebo = aipw(x, _shuffled(t, clusters), y, clusters, folds)
    out_one = {}
    for org in sorted({r.collection for r in rows}):
        idx = [i for i, r in enumerate(rows) if r.collection != org]
        sub = aipw([x[i] for i in idx], [t[i] for i in idx], [y[i] for i in idx],
                   [clusters[i] for i in idx], [folds[i] for i in idx])
        out_one[org] = sub["estimate"]
    worst = max(zip(main["smd"], names, strict=True))
    lo, hi = main["ci95"]
    sign = math.copysign(1, main["estimate"])
    checks = {
        "overlap": main["overlap"] >= MIN_OVERLAP,
        "balance": worst[0] < MAX_SMD,
        "placebo": (placebo["ci95"][0] <= 0 <= placebo["ci95"][1]
                    and abs(placebo["estimate"]) < MAX_PLACEBO),
        "stability": all(math.copysign(1, v) == sign for v in out_one.values()),
        "precision": lo > 0 or hi < 0,
    }
    return {"treatment": name, **{k: v for k, v in main.items() if k != "smd"},
            "worst_smd": {"covariate": worst[1], "value": worst[0]},
            "placebo": {"estimate": placebo["estimate"], "ci95": placebo["ci95"]},
            "leave_one_organisation_out": out_one, "checks": checks,
            "supported": all(checks.values())}


def evaluate(tracker: ReplayTracker) -> dict[str, Any]:
    rows = rows_at(tracker, K)
    return {"as_of_days": K, "issues": len(rows), "releases": len({r.release for r in rows}),
            "organisations": len({r.collection for r in rows}),
            "slip_rate": sum(r.label for r in rows) / len(rows),
            "treatments": [treatment(rows, name) for name in TREATMENTS]}


def _pp(v: float) -> str:
    return f"{100 * v:+.1f}"


def to_markdown(result: dict[str, Any]) -> str:
    lines = [f"# Causal risk evaluation ({result['issues']:,} issues, {result['releases']:,} "
             f"releases, {result['organisations']} organisations, as of {result['as_of_days']} "
             "days before release)", "",
             "| treatment | treated | naive (pp) | AIPW (pp) | 95% | overlap | worst SMD | "
             "placebo (pp) | stability | supported |",
             "|---|---:|---:|---:|---|---:|---|---:|---|---|"]
    for r in result["treatments"]:
        c = r["checks"]
        mark = {True: "pass", False: "FAIL"}
        lo, hi = r["ci95"]
        lines.append(
            f"| {r['treatment']} | {r['treated']:,} | {_pp(r['naive'])} | {_pp(r['estimate'])} "
            f"| {_pp(lo)} to {_pp(hi)} ({mark[c['precision']]}) | {r['overlap']:.1%} "
            f"({mark[c['overlap']]}) | {r['worst_smd']['covariate']} "
            f"{r['worst_smd']['value']:.3f} ({mark[c['balance']]}) | "
            f"{_pp(r['placebo']['estimate'])} ({mark[c['placebo']]}) | {mark[c['stability']]} | "
            f"{'yes' if r['supported'] else 'no'} |")
    return "\n".join(lines) + "\n"
