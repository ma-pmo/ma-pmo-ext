# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Policy update evaluation (docs/POLICY-EVAL.md): three arms, no outcome from the future."""
from __future__ import annotations

from datetime import date, timedelta

from ma_pmo.benchmark import policy
from ma_pmo.benchmark.run import Row

SCORE = {"blocked": 0.9, "stalled": 0.7, "moving": 0.3}


def _rows(start: date, months: int, per_month: int, slip: dict[str, float],
          org: str = "acme") -> list[Row]:
    """`per_month` releases a month, ten issues each, a fixed share of each kind slipping."""
    rows, n = [], 0
    for m in range(months):
        for i in range(per_month):
            day = start + timedelta(days=30 * m + i * (30 // per_month))
            rel = (org, f"v{m}-{i}")
            for kind, share in slip.items():
                for j in range(10):
                    n += 1
                    rows.append(Row(release=rel, collection=org, release_date=day,
                                    key=f"{org}-{n}", features={}, a4=SCORE[kind],
                                    label=int(j < round(share * 10))))
    return rows


def test_fit_policy_rates_and_threshold():
    rows = _rows(date(2025, 1, 1), 1, 1, {"blocked": 0.9, "stalled": 0.9, "moving": 0.5})
    pol = policy.fit_policy(policy.outcomes(rows))
    assert pol.rates == {"blocked": 0.9, "stalled": 0.9, "moving": 0.5}
    assert pol.used_until == date(2025, 1, 2)


def test_no_arm_uses_an_outcome_from_the_future():
    train = _rows(date(2024, 1, 1), 6, 4, {"blocked": 0.9, "stalled": 0.9, "moving": 0.5})
    test = _rows(date(2024, 7, 1), 8, 4, {"blocked": 0.9, "stalled": 0.9, "moving": 0.9})
    arms = policy.run_arms(train, test, k=14)
    assert policy.leaks(arms, test, 14) == 0
    for arm in arms.values():
        for pol in arm.policies[1:]:
            assert pol.since is not None and pol.used_until is not None
            assert pol.used_until < pol.since
    # the governed candidate is fitted before the check window
    for entry in arms["governed"].log:
        if entry["adopted"]:
            pol = next(p for p in arms["governed"].policies if p.since == entry["checkpoint"])
            assert pol.used_until < entry["checkpoint"] - policy.WINDOW


def test_a_leak_would_be_counted():
    train = _rows(date(2024, 1, 1), 2, 2, {"blocked": 0.9, "stalled": 0.9, "moving": 0.5})
    test = _rows(date(2024, 3, 1), 2, 2, {"blocked": 0.9, "stalled": 0.9, "moving": 0.5})
    arms = policy.run_arms(train, test, k=14)
    bad = policy.Policy({"blocked": 1.0, "stalled": 1.0, "moving": 1.0}, 1.0,
                        since=date(2024, 4, 1), used_until=date(2024, 4, 1))
    arms["react"].policies.append(bad)
    assert policy.leaks(arms, test, 14) >= 1


def test_react_follows_drift_and_governed_waits_for_a_check():
    # moving issues start to slip far more in the test period
    train = _rows(date(2024, 1, 1), 6, 4, {"blocked": 0.9, "stalled": 0.9, "moving": 0.3})
    test = _rows(date(2024, 7, 1), 10, 4, {"blocked": 0.9, "stalled": 0.9, "moving": 0.9})
    arms = policy.run_arms(train, test, k=14)
    assert arms["fixed"].policies[-1].rates["moving"] == 0.3
    assert arms["react"].policies[-1].rates["moving"] == 0.9
    gov = arms["governed"]
    assert gov.log and all("checkpoint" in e for e in gov.log)
    # no change can happen before the check window holds outcomes the candidate was not fitted on
    first = min(e["checkpoint"] for e in gov.log if e["adopted"])
    assert first >= date(2024, 7, 1) + policy.WINDOW
    assert gov.policies[-1].rates["moving"] > 0.3


def test_measure_and_verdict():
    train = _rows(date(2024, 1, 1), 6, 4, {"blocked": 0.9, "stalled": 0.9, "moving": 0.3})
    test = _rows(date(2024, 7, 1), 10, 4, {"blocked": 0.9, "stalled": 0.9, "moving": 0.9})
    result = policy.compare(train, test, 14)
    for name in policy.ARMS:
        m = result["arms"][name]
        assert 0 <= m["to_people"] <= 1 and m["months_over"] <= m["months_counted"]
    assert result["leaks"] == 0
    got = policy.verdict(result)
    assert set(got) == {"C1_constraint", "C2_monthly", "C3_quality", "C4_workload",
                        "no_leakage", "H2_react_breaks_more"}
    # with drift, the governed arm ends up better calibrated than the fixed one
    assert result["arms"]["governed"]["brier"] < result["arms"]["fixed"]["brier"]


def test_checkpoints_are_month_starts_within_the_test():
    test = _rows(date(2024, 7, 20), 2, 1, {"moving": 0.5})
    days = policy.checkpoints(test, 14)
    assert all(d.day == 1 for d in days)
    assert days[0] >= date(2024, 7, 6)
