# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Probabilistic burn-up of a project (roadmap 16, step 1; docs/SCHEDULE-EVAL.md).

Release profiles (benchmark/schedule.py) hold, for each training release of the public Jira
benchmark and each task state, the share of open tasks never resolved and the days from T to
resolution of the others, as 21 quantile points. `simulate` draws
one release per run and every open task's days from that release's profile for its state, so the
tasks of a run are slow or fast together. A task cannot finish before the tasks it depends on.

The evaluation did not adopt it (two runs, neither met both criteria), so the product does not
show it: only `ma-pmo benchmark schedule` runs it.
"""
from __future__ import annotations

import bisect
import math
import random
from typing import Any

FORMAT = "ma-pmo-schedule-profiles/1"
STATES = ("not_started", "started", "in_review")
POINTS = [i / 20 for i in range(21)]  # min, 5%, ..., 95%, max
RUNS, SEED = 10_000, 0
REVIEW_WORDS = ("review", "resolved", "verif")  # as risk_features.py reads a status


def state(task: dict[str, Any]) -> str | None:
    """None for a finished task."""
    progress = float(task.get("percent_complete", 0) or 0)
    if progress >= 100:
        return None
    status = str(task.get("status") or "").lower()
    if any(w in status for w in REVIEW_WORDS):
        return "in_review"
    return "started" if progress > 0 else "not_started"


def profile(days: list[float | None]) -> dict[str, Any] | None:
    """Never-resolved share and the 21 quantile points of the others' days; None if empty."""
    if not days:
        return None
    done = sorted(d for d in days if d is not None)
    never = 1 - len(done) / len(days)
    if not done:
        return {"n": len(days), "never": 1.0, "q": None}
    q = []
    for p in POINTS:
        x = p * (len(done) - 1)
        lo = math.floor(x)
        hi = min(lo + 1, len(done) - 1)
        q.append(round(done[lo] + (done[hi] - done[lo]) * (x - lo), 3))
    return {"n": len(days), "never": round(never, 5), "q": q}


def _draw(prof: dict[str, Any], u: float) -> float:
    if u < prof["never"] or not prof["q"]:
        return math.inf
    v = (u - prof["never"]) / (1 - prof["never"])
    i = min(bisect.bisect_right(POINTS, v) - 1, len(POINTS) - 2)
    q = prof["q"]
    return q[i] + (q[i + 1] - q[i]) * (v - POINTS[i]) / (POINTS[i + 1] - POINTS[i])


def _order(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Dependencies first; a cycle is cut where it is found."""
    by = {t["task_id"]: t for t in tasks}
    seen: set[str] = set()
    out: list[dict[str, Any]] = []

    def visit(tid: str, path: set[str]) -> None:
        if tid in seen or tid in path or tid not in by:
            return
        for d in by[tid].get("deps") or []:
            visit(d, path | {tid})
        seen.add(tid)
        out.append(by[tid])

    for t in tasks:
        visit(t["task_id"], set())
    return out


def simulate(tasks: list[dict[str, Any]], horizon_days: float, profiles: dict[str, Any],
             runs: int = RUNS, seed: int = SEED) -> dict[str, Any]:
    """The burn-up of `tasks` over `horizon_days`: done-count distribution, P50/P80 counts, the
    chance all are done, and the P50/P80 days by which all are done (None if not reached)."""
    releases, pooled = profiles["releases"], profiles["pooled"]
    order = _order(tasks)
    states = {t["task_id"]: state(t) for t in order}
    open_ids = [t["task_id"] for t in order if states[t["task_id"]] is not None]
    rng = random.Random(seed)
    counts = [0] * (len(open_ids) + 1)
    ends: list[float] = []
    for _ in range(runs):
        rel = releases[rng.randrange(len(releases))]
        finish: dict[str, float] = {}
        for t in order:
            tid, st = t["task_id"], states[t["task_id"]]
            if st is None:
                finish[tid] = 0.0
                continue
            own = _draw(rel.get(st) or pooled[st], rng.random())
            finish[tid] = max([own] + [finish[d] for d in t.get("deps") or [] if d in finish])
        counts[sum(finish[t] <= horizon_days for t in open_ids)] += 1
        ends.append(max((finish[t] for t in open_ids), default=0.0))
    ends.sort()

    def count_at(p: float) -> int:  # the count reached in at least share p of the runs
        need, total = p * runs, 0
        for c in range(len(counts) - 1, -1, -1):
            total += counts[c]
            if total >= need:
                return c
        return 0

    def end_at(p: float) -> float | None:
        x = ends[min(runs - 1, math.ceil(p * runs) - 1)]
        return None if math.isinf(x) else round(x, 2)

    return {"open": len(open_ids), "done": len(order) - len(open_ids), "runs": runs,
            "horizon_days": horizon_days, "counts": counts,
            "p50_count": count_at(0.5), "p80_count": count_at(0.8),
            "chance_all": round(counts[-1] / runs, 4),
            "p50_days": end_at(0.5), "p80_days": end_at(0.8)}


def pit(result: dict[str, Any], actual: int) -> float:
    """P(X < actual) + P(X = actual) / 2 over the simulated done counts."""
    counts, runs = result["counts"], result["runs"]
    below = sum(counts[:actual])
    same = counts[actual] if actual < len(counts) else 0
    return (below + same / 2) / runs
