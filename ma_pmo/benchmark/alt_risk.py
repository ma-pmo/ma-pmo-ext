# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo benchmark alt-risk DATA`: can a moved deadline carry a chance of slipping?

Roadmap 14, step 2. Method and criteria are in docs/ALT-RISK-EVAL.md and were committed before
this ran:

- the forest of roadmap 13 fitted on rows taken 7, 14, 21, 28 and 42 days before each training
  release, pooled, so that `days_left` varies;
- on each test release, 14 days before its date D, a deadline moved by d days (0, 7, 14, 28) is
  scored with the same features and `days_left` = 14 + d;
- its outcome: the issue is not resolved, in any version, by D + d plus one day of grace.

Population for the moved deadlines: every issue scheduled and open at T in a test release,
including those the benchmark leaves out as resolved late in the same release (they are exactly
the issues a later deadline could catch). At d = 0 the benchmark's own rows and label are also
measured (criterion 1).

Needs scikit-learn: pip install "ma-pmo[benchmark]".
"""
from __future__ import annotations

import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from ma_pmo.agents.risk_features import NAMES, task_features
from ma_pmo.benchmark.history import GRACE
from ma_pmo.benchmark.predict import _forest, _scores, contract_rows
from ma_pmo.benchmark.replay import ReplayTracker, as_of, portfolio_id
from ma_pmo.benchmark.run import Row, _ece, metrics, split

OFFSETS = (7, 14, 21, 28, 42)
K = 14
MOVES = (0, 7, 14, 28)
RESAMPLES, SEED = 1000, 7
MIN_PR_AUC, MAX_ECE_NOW = 0.95, 0.05
MIN_ROC_AUC, MAX_ECE_MOVED = 0.75, 0.10


def roc_auc(y: list[int], p: list[float]) -> float | None:
    """Chance that a positive scores above a negative (ties count half)."""
    pos = sum(y)
    neg = len(y) - pos
    if not pos or not neg:
        return None
    order = sorted(range(len(p)), key=lambda i: p[i])
    ranks = [0.0] * len(p)
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and p[order[j]] == p[order[i]]:
            j += 1
        for x in order[i:j]:
            ranks[x] = (i + j + 1) / 2
        i = j
    return (sum(r for r, v in zip(ranks, y, strict=True) if v) - pos * (pos + 1) / 2) / (pos * neg)


def moved_rows(tracker: ReplayTracker, refs: set[tuple[str, str]]
               ) -> list[tuple[tuple[str, str], dict[str, float], dict[int, int]]]:
    """(release, features at T, {d: not done by D + d}) for every issue open at T."""
    out = []
    for ref in sorted(refs):
        release = tracker.releases[ref]
        day = release.release_date - timedelta(days=K)
        t = as_of(day)
        status = tracker.get_portfolio_status(portfolio_id(release, K))
        if not status["projects"]:
            continue
        feats = task_features(status["projects"][0], t.date())
        for h in tracker.issues[ref]:
            if h.key not in feats or not h.scheduled(release.version_id, t):
                continue
            labels = {}
            for d in MOVES:
                due = datetime.combine(release.release_date + timedelta(days=d),
                                       datetime.min.time()) + GRACE
                labels[d] = int(not h.resolved_at(due))
            out.append((ref, feats[h.key], labels))
    return out


def _moved(features: dict[str, float], d: int) -> dict[str, float]:
    return {**features, "days_left": float(K + d)}


def score_moves(model: Any, rows: list) -> dict[int, list[float]]:
    out = {}
    for d in MOVES:
        fake = [Row(ref, "", date.min, "", _moved(f, d), 0.0, 0) for ref, f, _ in rows]
        s = _scores(model, fake, NAMES)
        out[d] = [s[id(r)] for r in fake]
    return out


def _per_move(rows: list, scores: dict[int, list[float]], idx: list[int]) -> dict[int, Any]:
    out = {}
    for d in MOVES:
        y = [rows[i][2][d] for i in idx]
        p = [scores[d][i] for i in idx]
        out[d] = {"mean_score": sum(p) / len(p), "observed": sum(y) / len(y),
                  "roc_auc": roc_auc(y, p), "ece": _ece(y, p)}
    return out


def _bootstrap(rows: list, scores: dict[int, list[float]]
               ) -> dict[int, dict[str, list[float] | None]]:
    by_release: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, (ref, _, _) in enumerate(rows):
        by_release[ref].append(i)
    refs = sorted(by_release)
    rng = random.Random(SEED)
    draws: dict[int, dict[str, list[float]]] = {
        d: {"roc_auc": [], "ece": [], "mean_score": [], "observed": []} for d in MOVES}
    for _ in range(RESAMPLES):
        idx = [i for ref in rng.choices(refs, k=len(refs)) for i in by_release[ref]]
        got = _per_move(rows, scores, idx)
        for d in MOVES:
            for key, v in got[d].items():
                if v is not None:
                    draws[d][key].append(v)
    lo, hi = int(0.025 * RESAMPLES), int(0.975 * RESAMPLES) - 1

    def ci(v: list[float]) -> list[float] | None:
        v = sorted(v)
        return [round(v[lo], 4), round(v[hi], 4)] if len(v) == RESAMPLES else None

    return {d: {k: ci(v) for k, v in m.items()} for d, m in draws.items()}


def pooled(tracker: ReplayTracker, offsets: tuple[int, ...] = OFFSETS
           ) -> tuple[list[Row], list[Row], dict[int, int], int]:
    """Training rows at every offset (the training releases of the 14-day split), the 14-day
    test rows, rows per offset, and labelled issues without features at 14 days."""
    rows14, missing = contract_rows(tracker, K)
    train14, test14 = split(rows14)
    train_refs = {r.release for r in train14}
    out: list[Row] = []
    per_offset = {}
    for k in offsets:
        rows = train14 if k == K else [r for r in contract_rows(tracker, k)[0]
                                        if r.release in train_refs]
        per_offset[k] = len(rows)
        out += rows
    return out, test14, per_offset, missing


def evaluate(tracker: ReplayTracker) -> dict[str, Any]:
    train, test14, per_offset, missing = pooled(tracker)
    train_refs = {r.release for r in train}
    test_refs = {r.release for r in test14}
    model = _forest(train, NAMES)
    now = _scores(model, test14, NAMES)
    current = metrics(test14, lambda r: now[id(r)])
    moved = moved_rows(tracker, test_refs)
    scores = score_moves(model, moved)
    per = _per_move(moved, scores, list(range(len(moved))))
    intervals = _bootstrap(moved, scores)
    means = [per[d]["mean_score"] for d in MOVES]
    later = [d for d in MOVES if d]
    criteria = {
        "now": {"pr_auc": current["pr_auc"], "ece": current["ece"],
                "pass": current["pr_auc"] >= MIN_PR_AUC and current["ece"] <= MAX_ECE_NOW},
        "responds": {"means": [round(m, 4) for m in means],
                     "pass": all(a > b for a, b in zip(means, means[1:], strict=False))},
        "ranks": {"roc_auc": {d: per[d]["roc_auc"] for d in later},
                  "pass": all((per[d]["roc_auc"] or 0) >= MIN_ROC_AUC for d in later)},
        "rate": {"ece": {d: per[d]["ece"] for d in later},
                 "pass": all(per[d]["ece"] <= MAX_ECE_MOVED for d in later)},
    }
    importance = dict(sorted(((n, round(float(v), 4)) for n, v in
                              zip(NAMES, model.feature_importances_, strict=True)),
                             key=lambda kv: -kv[1]))
    return {"missing_features": missing, "train_rows": per_offset,
            "train_releases": len(train_refs), "test_releases": len(test_refs),
            "test_rows_now": len(test14), "moved_issues": len(moved),
            "now": current, "moves": per, "intervals": intervals,
            "criteria": criteria, "pass": all(c["pass"] for c in criteria.values()),
            "importance": importance}


def _f(x: float | None, n: int = 3) -> str:
    return "n/a" if x is None else f"{x:.{n}f}"


def to_markdown(r: dict[str, Any]) -> str:
    c, now = r["criteria"], r["now"]
    lines = [
        f"Fitted on {r['train_releases']} training releases, rows per offset "
        + ", ".join(f"{k} days {n}" for k, n in r["train_rows"].items())
        + f". Test: {r['test_releases']} releases, {r['test_rows_now']} benchmark rows at 14 days, "
        f"{r['moved_issues']} issues open at T for the moved deadlines.",
        "",
        f"At the current deadline (benchmark label): PR-AUC {now['pr_auc']} "
        f"{now['pr_auc_ci']}, ROC-AUC {now['roc_auc']}, Brier {now['brier']}, ECE {now['ece']}.",
        "",
        "| deadline moved by | mean score | observed not done | ROC-AUC [95%] | ECE [95%] |",
        "|---|---:|---:|---|---|",
    ]
    for d in MOVES:
        m, iv = r["moves"][d], r["intervals"][d]
        lines.append(f"| {d} days | {m['mean_score']:.3f} | {m['observed']:.3f} | "
                     f"{_f(m['roc_auc'])} {iv['roc_auc']} | {m['ece']:.3f} {iv['ece']} |")
    lines += ["", "Feature importance: " + ", ".join(f"{k} {v}" for k, v in
                                                     list(r["importance"].items())[:6]) + ".",
              "", "| # | criterion | result | pass |", "|---|---|---|---|",
              f"| 1 | PR-AUC ≥ 0.95, ECE ≤ 0.05 at the current deadline | "
              f"{c['now']['pr_auc']}, {c['now']['ece']} | {'yes' if c['now']['pass'] else 'no'} |",
              f"| 2 | mean score falls at each step | {c['responds']['means']} | "
              f"{'yes' if c['responds']['pass'] else 'no'} |",
              "| 3 | ROC-AUC ≥ 0.75 at d = 7, 14, 28 | "
              + ", ".join(_f(v) for v in c["ranks"]["roc_auc"].values())
              + f" | {'yes' if c['ranks']['pass'] else 'no'} |",
              "| 4 | ECE ≤ 0.10 at d = 7, 14, 28 | "
              + ", ".join(_f(v) for v in c["rate"]["ece"].values())
              + f" | {'yes' if c['rate']['pass'] else 'no'} |",
              "", f"Criteria 1 to 4: {'pass' if r['pass'] else 'fail'}."]
    return "\n".join(lines) + "\n"


def alternatives_said(model_path: str | None = None) -> dict[str, Any]:
    """Criterion 6: on the review evaluation's cases with alternatives on, every alternative has
    a score or the reason it has none. With `model_path`, A4's learned scorer is switched on."""
    import os

    from ma_pmo.core.config import get_settings
    from ma_pmo.eval import review

    saved = os.environ.get("MA_PMO_A4_MODEL")
    if model_path:
        os.environ["MA_PMO_A4_MODEL"] = model_path
    get_settings.cache_clear()
    try:
        offered, said, scored = 0, 0, 0
        reasons: dict[str, int] = defaultdict(int)
        for case in review.cases():
            got = review.run_with(review.portfolio(case), review.workflow("+alternatives"),
                                  alternatives=True)
            for o in got["outputs"]:
                if o["schema"] != "review.v1" or o["data"].get("verdict") != "ALTERNATIVE":
                    continue
                offered += 1
                risk = (o["data"].get("alternative") or {}).get("risk") or {}
                if risk.get("if_chosen") is not None:
                    scored += 1
                    said += 1
                elif risk.get("reason"):
                    reasons[risk["reason"]] += 1
                    said += 1
        return {"offered": offered, "said": said, "scored": scored, "reasons": dict(reasons),
                "pass": offered > 0 and said == offered}
    finally:
        if saved is None:
            os.environ.pop("MA_PMO_A4_MODEL", None)
        else:
            os.environ["MA_PMO_A4_MODEL"] = saved
        get_settings.cache_clear()
