# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Roadmap 17 (docs/CAUSAL-WITHIN-EVAL.md): release fixed effects remove what a release shares."""
from __future__ import annotations

import random
from datetime import date

import pytest

pytest.importorskip("numpy")

from ma_pmo.benchmark import causal_within as cw  # noqa: E402
from ma_pmo.benchmark.causal import COVARIATES as ALL_COVARIATES  # noqa: E402
from ma_pmo.benchmark.run import Row  # noqa: E402

TRUE_EFFECT = 0.10


def _rows(effect: float = TRUE_EFFECT, releases: int = 400, per: int = 20) -> list[Row]:
    """Each release has its own pace: slow releases have more unassigned issues and slip more
    (release-level confounding). Within a release, priority raises both. Being unassigned adds
    `effect` to the chance of slipping."""
    rng = random.Random(2)
    rows = []
    for r in range(releases):
        slow = rng.random()
        org = "acme" if r % 2 else "beta"
        for i in range(per):
            priority = rng.choice([0.0, 1.0, 2.0])
            unassigned = rng.random() < 0.1 + 0.5 * slow + 0.1 * priority
            p = 0.05 + 0.5 * slow + 0.05 * priority + (effect if unassigned else 0.0)
            features = {c: 0.0 for c in ALL_COVARIATES}
            features.update(priority=priority, has_assignee=float(not unassigned), started=1.0,
                            blocked_by_open=0.0)
            rows.append(Row(release=(org, f"v{r}"), collection=org, release_date=date(2026, 1, 1),
                            key=f"K-{r}-{i}", features=features, a4=0.3,
                            label=int(rng.random() < min(p, 1.0))))
    return rows


def test_fixed_effects_recover_the_effect_the_naive_difference_overstates():
    got = cw.treatment(_rows(), "unassigned")
    lo, hi = got["ci95"]
    assert lo <= TRUE_EFFECT <= hi and got["naive"] > hi  # the naive one carries the release
    c = got["checks"]
    assert c["precision"] and c["stability"] and c["overlap"]
    # priority raises the treatment inside a release here, so balance is rightly not met even
    # though the regression adjusts for it
    assert not c["balance"] and got["worst_smd"]["covariate"] == "priority"
    plo, phi = got["placebo"]["ci95"]
    assert plo <= 0 <= phi


def test_no_effect_is_not_found_and_overlap_counts_mixed_releases():
    got = cw.treatment(_rows(effect=0.0), "unassigned")
    lo, hi = got["ci95"]
    assert lo <= 0 <= hi and not got["supported"]
    share, ok = cw.overlap([1, 1, 0, 0, 1, 1], ["a", "a", "a", "a", "b", "b"])
    assert ok == {"a"} and share == 4 / 6


def test_balance_uses_differences_within_releases():
    # release a: treated issues are older by 10 days; release b: nobody differs
    x = [[0.0], [10.0], [0.0], [10.0], [100.0], [100.0]]
    t = [0, 1, 0, 1, 0, 1]
    [smd] = cw.balance(x, t, ["a", "a", "a", "a", "b", "b"], {"a", "b"})
    assert smd > 0.1
    [same] = cw.balance([[5.0], [5.0], [9.0], [9.0]], [0, 1, 0, 1], ["a", "a", "b", "b"],
                        {"a", "b"})
    assert same == 0.0
