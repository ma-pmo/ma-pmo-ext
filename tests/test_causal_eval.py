# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Causal risk evaluation (docs/CAUSAL-EVAL.md): the estimator recovers a known effect."""
from __future__ import annotations

import random
from datetime import date

import pytest

pytest.importorskip("sklearn")

from ma_pmo.benchmark import causal  # noqa: E402
from ma_pmo.benchmark.run import Row  # noqa: E402

TRUE_EFFECT = 0.20


def _rows(n: int = 3000) -> list[Row]:
    """Priority makes a block more likely and a slip more likely (a confounder); a block adds
    20 points to the chance of slipping."""
    rng = random.Random(1)
    rows = []
    for i in range(n):
        priority = rng.choice([0.0, 1.0, 2.0, 3.0, 4.0])
        blocked = rng.random() < 0.15 + 0.15 * priority
        p = 0.1 + 0.1 * priority + (TRUE_EFFECT if blocked else 0.0)
        org = "acme" if i % 3 else "beta"
        features = {c: 0.0 for c in causal.COVARIATES}
        features.update(priority=priority, blocked_by_open=float(blocked), started=1.0,
                        has_assignee=1.0)
        rows.append(Row(release=(org, f"v{i % 300}"), collection=org,
                        release_date=date(2026, 1, 1), key=f"K-{i}", features=features,
                        a4=0.3, label=int(rng.random() < p)))
    return rows


def test_aipw_recovers_the_effect_that_the_naive_difference_overstates():
    got = causal.treatment(_rows(), "blocked")
    lo, hi = got["ci95"]
    assert lo <= TRUE_EFFECT <= hi
    assert got["naive"] > hi  # confounded by priority
    checks = got["checks"]
    assert checks["precision"] and checks["stability"] and checks["overlap"] and checks["balance"]
    # with 3,000 rows the placebo's noise is about 2 points: only its interval is checked here
    # (the 1-point bar is for the benchmark's size)
    lo, hi = got["placebo"]["ci95"]
    assert lo <= 0 <= hi
