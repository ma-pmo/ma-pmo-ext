# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo benchmark policy DIR`: how should A4's review policy change as outcomes come in?

A4's review policy is its confidence table (slip rate per evidence kind) and the risk-controlled
threshold τ fitted with it: alerts at or above τ are committed without a person. Three arms run
it over the test period, changing it (or not) on the first day of every month:

- **fixed**: the policy fitted on the training releases, never changed;
- **react**: the slip rates of the outcomes that became known in the last 90 days, and τ fitted
  on those same outcomes, adopted at once;
- **governed**: a candidate fitted on every outcome known before the last 90 days, adopted only
  if, on the last 90 days, its Brier score beats the current policy's (bootstrap interval below
  0) and at most α of the alerts at or above its τ are wrong.

Each test issue is decided by the policy in force at its as-of date. Method and criteria were set
before the first run (docs/POLICY-EVAL.md); this is not reinforcement learning (no exploration,
the policy does not change what is observed).
"""
from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from ma_pmo.agents.risk_calibration import KINDS
from ma_pmo.benchmark.calibrate import KIND_OF_SCORE
from ma_pmo.benchmark.history import GRACE
from ma_pmo.benchmark.replay import ReplayTracker
from ma_pmo.benchmark.run import Row, _ece, rows_at, split
from ma_pmo.benchmark.trust import _per_organisation_ece, brier
from ma_pmo.core.risk_control import Group, threshold

ALPHA, DELTA = 0.15, 0.1
WINDOW = timedelta(days=90)  # react's lookback, and governed's check
REACT_MIN_KIND = 30  # react keeps a kind's rate with fewer recent outcomes than this
CHECK_MIN = 300  # governed changes nothing with fewer outcomes in its check
MONTH_MIN = 50  # months counted for the monthly constraint need this many committed alerts
ROUNDS = 1000
ARMS = ("fixed", "react", "governed")


@dataclass(frozen=True)
class Outcome:
    known: date  # release date + grace: from this day on the outcome may be used
    kind: str
    label: int  # 1: slipped
    release: tuple[str, str]


@dataclass
class Policy:
    rates: dict[str, float]
    tau: float
    since: date | None = None  # the checkpoint it was adopted at (None: the initial policy)
    used_until: date | None = None  # the latest known date among the outcomes it was fitted on

    def p(self, kind: str) -> float:
        return self.rates[kind]

    def commits(self, kind: str) -> bool:
        return self.rates[kind] >= self.tau - 1e-12


@dataclass
class Arm:
    name: str
    policies: list[Policy]
    log: list[dict[str, Any]] = field(default_factory=list)

    def at(self, day: date) -> Policy:
        """The policy in force on `day`: the latest adopted on or before it."""
        current = self.policies[0]
        for pol in self.policies[1:]:
            if pol.since is not None and pol.since <= day:
                current = pol
        return current


def outcomes(rows: list[Row]) -> list[Outcome]:
    return sorted((Outcome(r.release_date + GRACE, KIND_OF_SCORE[r.a4], r.label, r.release)
                   for r in rows), key=lambda o: o.known)


def _tau(rates: dict[str, float], data: list[Outcome]) -> float:
    counts: dict[str, list[int]] = defaultdict(list)
    for o in data:
        counts[o.kind].append(o.label)
    return threshold([Group(rates[k], len(ls), len(ls) - sum(ls)) for k, ls in counts.items()],
                     ALPHA, DELTA)


def fit_policy(data: list[Outcome], fallback: dict[str, float] | None = None,
               min_kind: int = 1) -> Policy:
    """Slip rate per kind (a kind with fewer than `min_kind` outcomes keeps `fallback`), and τ
    fitted on the same outcomes."""
    rates = {}
    for kind in KINDS:
        labels = [o.label for o in data if o.kind == kind]
        if len(labels) >= min_kind and labels:
            rates[kind] = sum(labels) / len(labels)
        else:
            rates[kind] = (fallback or {}).get(kind, 0.5)
    return Policy(rates, _tau(rates, data), used_until=max((o.known for o in data), default=None))


def _release_sums(data: list[Outcome], a: Policy, b: Policy) -> list[tuple[float, int]]:
    """Per release: (sum of squared-error differences b - a, issues)."""
    sums: dict[tuple[str, str], list[float]] = defaultdict(lambda: [0.0, 0])
    for o in data:
        s = sums[o.release]
        s[0] += (b.p(o.kind) - o.label) ** 2 - (a.p(o.kind) - o.label) ** 2
        s[1] += 1
    return [(v[0], int(v[1])) for _, v in sorted(sums.items())]


def bootstrap(per_release: list[tuple[float, int]], seed: int = 0,
              rounds: int = ROUNDS) -> tuple[float, float]:
    """95% interval of the Brier difference, resampling releases."""
    rng = random.Random(seed)
    diffs = []
    for _ in range(rounds):
        pick = rng.choices(per_release, k=len(per_release))
        diffs.append(sum(d for d, _ in pick) / sum(n for _, n in pick))
    diffs.sort()
    return diffs[int(0.025 * rounds)], diffs[int(0.975 * rounds) - 1]


def checkpoints(test: list[Row], k: int) -> list[date]:
    days = [r.release_date - timedelta(days=k) for r in test]
    first, last = min(days), max(days)
    out, d = [], date(first.year, first.month, 1)
    if d < first:
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    while d <= last:
        out.append(d)
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return out


def run_arms(train: list[Row], test: list[Row], k: int) -> dict[str, Arm]:
    every = outcomes(train + test)
    initial = fit_policy(outcomes(train))
    arms = {name: Arm(name, [initial]) for name in ARMS}
    for day in checkpoints(test, k):
        known = [o for o in every if o.known < day]
        recent = [o for o in known if o.known >= day - WINDOW]
        # react: the last 90 days, at once
        react = arms["react"]
        if recent:
            pol = fit_policy(recent, react.policies[-1].rates, REACT_MIN_KIND)
            last = react.policies[-1]
            if pol.rates != last.rates or pol.tau != last.tau:
                pol.since = day
                react.policies.append(pol)
                react.log.append({"checkpoint": day, "outcomes": len(recent),
                                  "rates": {kk: round(v, 4) for kk, v in pol.rates.items()},
                                  "tau": pol.tau})
        # governed: fit before the last 90 days, check on them
        gov = arms["governed"]
        entry: dict[str, Any] = {"checkpoint": day, "check_outcomes": len(recent),
                                 "adopted": False}
        if len(recent) < CHECK_MIN:
            entry["reason"] = "too few outcomes in the check"
        else:
            current = gov.policies[-1]
            candidate = fit_policy([o for o in known if o.known < day - WINDOW])
            lo, hi = bootstrap(_release_sums(recent, current, candidate))
            chosen = [o.label for o in recent if candidate.commits(o.kind)]
            wrong = (1 - sum(chosen) / len(chosen)) if chosen else 0.0
            entry.update({"brier_current": round(brier([o.label for o in recent],
                                                       [current.p(o.kind) for o in recent]), 4),
                          "brier_candidate": round(brier([o.label for o in recent],
                                                         [candidate.p(o.kind) for o in recent]),
                                                   4),
                          "difference_ci95": [round(lo, 4), round(hi, 4)],
                          "candidate_tau": candidate.tau, "candidate_wrong": round(wrong, 4),
                          "candidate_rates": {kk: round(v, 4)
                                              for kk, v in candidate.rates.items()}})
            if hi >= 0:
                entry["reason"] = "Brier not lower"
            elif wrong > ALPHA:
                entry["reason"] = "constraint not met on the check"
            else:
                candidate.since = day
                gov.policies.append(candidate)
                entry.update(adopted=True, reason="passed")
        gov.log.append(entry)
    return arms


def leaks(arms: dict[str, Arm], test: list[Row], k: int) -> int:
    """Policies fitted on an outcome known on or after their checkpoint, plus test issues
    decided by a policy adopted after their as-of date. Must be 0."""
    bad = sum(1 for arm in arms.values() for pol in arm.policies[1:]
              if pol.since is not None and pol.used_until is not None
              and pol.used_until >= pol.since)
    for arm in arms.values():
        for r in test:
            day = r.release_date - timedelta(days=k)
            pol = arm.at(day)
            if pol.since is not None and pol.since > day:
                bad += 1
    return bad


def measure(arm: Arm, test: list[Row], k: int) -> dict[str, Any]:
    y, p, committed = [], [], []
    months: dict[str, list[int]] = defaultdict(list)
    for r in test:
        day = r.release_date - timedelta(days=k)
        pol = arm.at(day)
        kind = KIND_OF_SCORE[r.a4]
        y.append(r.label)
        p.append(pol.p(kind))
        if pol.commits(kind):
            committed.append(r.label)
            months[day.strftime("%Y-%m")].append(r.label)
    counted = {m: ls for m, ls in months.items() if len(ls) >= MONTH_MIN}
    over = sorted(m for m, ls in counted.items() if 1 - sum(ls) / len(ls) > ALPHA)
    return {
        "brier": round(brier(y, p), 4), "ece": _ece(y, p),
        "ece_per_organisation": _per_organisation_ece(test, p),
        "committed": len(committed),
        "wrong_rate": round(1 - sum(committed) / len(committed), 4) if committed else None,
        "to_people": round(1 - len(committed) / len(test), 4),
        "months_counted": len(counted), "months_over": len(over), "over": over,
        "changes": len(arm.policies) - 1,
    }


def compare(train: list[Row], test: list[Row], k: int) -> dict[str, Any]:
    arms = run_arms(train, test, k)
    measured = {name: measure(arm, test, k) for name, arm in arms.items()}
    # governed minus fixed, per test release
    sums: dict[tuple[str, str], list[float]] = defaultdict(lambda: [0.0, 0])
    for r in test:
        day = r.release_date - timedelta(days=k)
        kind = KIND_OF_SCORE[r.a4]
        s = sums[r.release]
        s[0] += ((arms["governed"].at(day).p(kind) - r.label) ** 2
                 - (arms["fixed"].at(day).p(kind) - r.label) ** 2)
        s[1] += 1
    lo, hi = bootstrap([(v[0], int(v[1])) for _, v in sorted(sums.items())])
    return {"k": k, "test_issues": len(test), "test_releases": len({r.release for r in test}),
            "organisations": len({r.collection for r in test}),
            "checkpoints": len(checkpoints(test, k)), "leaks": leaks(arms, test, k),
            "arms": measured, "governed_minus_fixed_brier_ci95": [round(lo, 4), round(hi, 4)],
            "governed_log": arms["governed"].log}


def verdict(main: dict[str, Any]) -> dict[str, bool]:
    a, b, c = (main["arms"][n] for n in ARMS)
    return {
        "C1_constraint": c["wrong_rate"] is not None and c["wrong_rate"] <= ALPHA,
        "C2_monthly": c["months_over"] <= a["months_over"],
        "C3_quality": main["governed_minus_fixed_brier_ci95"][1] < 0,
        "C4_workload": c["to_people"] <= a["to_people"],
        "no_leakage": main["leaks"] == 0,
        "H2_react_breaks_more": b["months_over"] > c["months_over"],
    }


def evaluate(tracker: ReplayTracker) -> dict[str, Any]:
    runs = []
    for k in (14, 28):
        train, test = split(rows_at(tracker, k))
        runs.append(compare(train, test, k))
    main = runs[0]
    criteria = verdict(main)
    adopt = all(v for n, v in criteria.items() if not n.startswith("H2"))
    return {"alpha": ALPHA, "delta": DELTA, "main": main, "criteria": criteria,
            "adopt_governed": adopt, "other": runs[1:]}


def to_markdown(result: dict[str, Any]) -> str:
    lines = ["# Policy update (A4 review policy, public Jira benchmark)", ""]
    for r in [result["main"], *result["other"]]:
        lines += [f"## {r['k']} days before release: {r['test_issues']} issues, "
                  f"{r['test_releases']} releases, {r['checkpoints']} checkpoints, "
                  f"leaks {r['leaks']}", "",
                  "| arm | Brier | ECE | ECE/org | committed | wrong | to people | "
                  "months over α | changes |",
                  "|---|---:|---:|---:|---:|---:|---:|---|---:|"]
        for name in ARMS:
            m = r["arms"][name]
            lines.append(f"| {name} | {m['brier']} | {m['ece']} | {m['ece_per_organisation']} | "
                         f"{m['committed']} | {m['wrong_rate']} | {m['to_people']} | "
                         f"{m['months_over']} of {m['months_counted']} | {m['changes']} |")
        lines += ["", f"Brier governed − fixed, 95%: {r['governed_minus_fixed_brier_ci95']}", ""]
    lines += ["Criteria: " + ", ".join(f"{k} {'pass' if v else 'FAIL'}"
                                      for k, v in result["criteria"].items()),
              f"Adopt governed: {'yes' if result['adopt_governed'] else 'no'}", ""]
    return "\n".join(lines)
