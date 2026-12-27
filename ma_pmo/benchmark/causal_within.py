# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo benchmark causal-within DIR`: the treatments' effects compared within a release.

Roadmap 17, docs/CAUSAL-WITHIN-EVAL.md (design and criteria fixed before any estimate). A linear
probability model with release fixed effects: every variable has its release mean subtracted,
then least squares, so only differences between issues of one release inform the estimate.
Standard errors are clustered by release (CR1). The checks are the first evaluation's five
(benchmark/causal.py), rewritten for this design.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from ma_pmo.benchmark.causal import MAX_PLACEBO, MAX_SMD, MIN_OVERLAP, TREATMENTS, _shuffled
from ma_pmo.benchmark.replay import ReplayTracker
from ma_pmo.benchmark.run import Row, rows_at

K = 14
COVARIATES = ("priority", "bug", "feature", "task", "age_days", "blocks", "has_estimate")
SHARE = (0.05, 0.95)  # a release counts for overlap when its treated share is within this


def _demean(cols: list[list[float]], clusters: list[Any]) -> list[list[float]]:
    by: dict[Any, list[int]] = defaultdict(list)
    for i, c in enumerate(clusters):
        by[c].append(i)
    out = []
    for col in cols:
        new = list(col)
        for idx in by.values():
            m = sum(col[i] for i in idx) / len(idx)
            for i in idx:
                new[i] = col[i] - m
        out.append(new)
    return out


def fixed_effects(x: list[list[float]], t: list[int], y: list[int],
                  clusters: list[Any]) -> dict[str, Any]:
    """The treatment's coefficient with release fixed effects, and its clustered interval."""
    import numpy as np

    cols = [[float(v) for v in t]] + [list(c) for c in zip(*x, strict=True)] if x \
        else [[float(v) for v in t]]
    dm = _demean(cols, clusters)
    yd = _demean([[float(v) for v in y]], clusters)[0]
    X, Y = np.asarray(dm, dtype=float).T, np.asarray(yd, dtype=float)
    keep = X.std(axis=0) > 0  # a covariate constant within every release drops out
    keep[0] = True
    X = X[:, keep]
    xtx_inv = np.linalg.pinv(X.T @ X)
    beta = xtx_inv @ X.T @ Y
    resid = Y - X @ beta
    groups: dict[Any, list[int]] = defaultdict(list)
    for i, c in enumerate(clusters):
        groups[c].append(i)
    meat = np.zeros((X.shape[1], X.shape[1]))
    for idx in groups.values():
        s = X[idx].T @ resid[idx]
        meat += np.outer(s, s)
    n, g = len(Y), len(groups)
    # CR1, with the fixed effects counted among the parameters
    p = X.shape[1] + g
    scale = (g / (g - 1)) * ((n - 1) / max(n - p, 1)) if g > 1 else 1.0
    var = scale * (xtx_inv @ meat @ xtx_inv)
    se = math.sqrt(max(float(var[0, 0]), 0.0))
    est = float(beta[0])
    return {"estimate": est, "se": se, "ci95": [est - 1.96 * se, est + 1.96 * se], "n": n}


def overlap(t: list[int], clusters: list[Any]) -> tuple[float, set[Any]]:
    """Share of issues in releases with a treated share within SHARE, and those releases."""
    by: dict[Any, list[int]] = defaultdict(list)
    for v, c in zip(t, clusters, strict=True):
        by[c].append(v)
    ok = {c for c, vs in by.items() if SHARE[0] <= sum(vs) / len(vs) <= SHARE[1]}
    return sum(len(by[c]) for c in ok) / len(t), ok


def balance(x: list[list[float]], t: list[int], clusters: list[Any],
            releases: set[Any]) -> list[float]:
    """Within-release standardized mean difference of each covariate, in `releases`."""
    idx = [i for i, c in enumerate(clusters) if c in releases]
    if not idx:
        return [math.inf] * (len(x[0]) if x else 0)
    sub_c = [clusters[i] for i in idx]
    out = []
    for j in range(len(x[0])):
        raw = [x[i][j] for i in idx]
        dm = _demean([raw], sub_c)[0]
        tr = [dm[k] for k, i in enumerate(idx) if t[i] == 1]
        un = [dm[k] for k, i in enumerate(idx) if t[i] == 0]
        r1 = [raw[k] for k, i in enumerate(idx) if t[i] == 1]
        r0 = [raw[k] for k, i in enumerate(idx) if t[i] == 0]
        if not tr or not un:
            out.append(math.inf)
            continue

        def var(v: list[float]) -> float:
            m = sum(v) / len(v)
            return sum((a - m) ** 2 for a in v) / len(v)

        sd = math.sqrt((var(r1) + var(r0)) / 2)
        diff = sum(tr) / len(tr) - sum(un) / len(un)
        out.append(0.0 if sd == 0 else abs(diff) / sd)
    return out


def treatment(rows: list[Row], name: str) -> dict[str, Any]:
    x = [[r.features[c] for c in COVARIATES] for r in rows]
    t = [TREATMENTS[name](r.features) for r in rows]
    y = [r.label for r in rows]
    clusters = [r.release for r in rows]
    main = fixed_effects(x, t, y, clusters)
    placebo = fixed_effects(x, _shuffled(t, clusters), y, clusters)
    share, releases = overlap(t, clusters)
    smd = balance(x, t, clusters, releases)
    worst = max(zip(smd, COVARIATES, strict=True)) if smd else (math.inf, "-")
    out_one = {}
    for org in sorted({r.collection for r in rows}):
        idx = [i for i, r in enumerate(rows) if r.collection != org]
        out_one[org] = fixed_effects([x[i] for i in idx], [t[i] for i in idx],
                                     [y[i] for i in idx], [clusters[i] for i in idx])["estimate"]
    treated = [yy for yy, tt in zip(y, t, strict=True) if tt]
    untreated = [yy for yy, tt in zip(y, t, strict=True) if not tt]
    naive = (sum(treated) / len(treated) - sum(untreated) / len(untreated)
             if treated and untreated else math.nan)
    lo, hi = main["ci95"]
    sign = math.copysign(1, main["estimate"])
    checks = {
        "overlap": share >= MIN_OVERLAP,
        "balance": worst[0] < MAX_SMD,
        "placebo": (placebo["ci95"][0] <= 0 <= placebo["ci95"][1]
                    and abs(placebo["estimate"]) < MAX_PLACEBO),
        "stability": all(math.copysign(1, v) == sign for v in out_one.values()),
        "precision": lo > 0 or hi < 0,
    }
    return {"treatment": name, **main, "treated": len(treated), "naive": naive,
            "overlap": share, "overlap_releases": len(releases),
            "worst_smd": {"covariate": worst[1], "value": worst[0]},
            "placebo": {"estimate": placebo["estimate"], "ci95": placebo["ci95"]},
            "leave_one_organisation_out": out_one, "checks": checks,
            "supported": all(checks.values())}


def evaluate(tracker: ReplayTracker) -> dict[str, Any]:
    rows = rows_at(tracker, K)
    return {"as_of_days": K, "design": "release fixed effects", "issues": len(rows),
            "releases": len({r.release for r in rows}),
            "organisations": len({r.collection for r in rows}),
            "slip_rate": sum(r.label for r in rows) / len(rows),
            "treatments": [treatment(rows, name) for name in TREATMENTS]}


def _pp(v: float) -> str:
    return f"{100 * v:+.1f}"


def to_markdown(result: dict[str, Any]) -> str:
    lines = [f"# Causal effects within a release ({result['issues']:,} issues, "
             f"{result['releases']:,} releases, {result['organisations']} organisations, as of "
             f"{result['as_of_days']} days before release)", "",
             "| treatment | treated | naive (pp) | FE (pp) | 95% | overlap | worst SMD | "
             "placebo (pp) | stability | supported |",
             "|---|---:|---:|---:|---|---:|---|---:|---|---|"]
    mark = {True: "pass", False: "FAIL"}
    for r in result["treatments"]:
        c = r["checks"]
        lo, hi = r["ci95"]
        lines.append(
            f"| {r['treatment']} | {r['treated']:,} | {_pp(r['naive'])} | {_pp(r['estimate'])} "
            f"| {_pp(lo)} to {_pp(hi)} ({mark[c['precision']]}) | {r['overlap']:.1%} "
            f"({mark[c['overlap']]}) | {r['worst_smd']['covariate']} "
            f"{r['worst_smd']['value']:.3f} ({mark[c['balance']]}) | "
            f"{_pp(r['placebo']['estimate'])} ({mark[c['placebo']]}) | {mark[c['stability']]} | "
            f"{'yes' if r['supported'] else 'no'} |")
    return "\n".join(lines) + "\n"
