# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Roadmap 16, step 1: probabilistic burn-up (docs/SCHEDULE-EVAL.md)."""
from __future__ import annotations

import random
from datetime import date

from test_benchmark_replay import T, _after_t, _tracker, doc

from ma_pmo.agents import schedule_mc as mc
from ma_pmo.benchmark import coverage, schedule
from ma_pmo.benchmark.replay import ReplayTracker, portfolio_id

FAST = {"n": 4, "never": 0.0, "q": [1.0] * 21}  # every task done in a day
NEVER = {"n": 4, "never": 1.0, "q": None}


def _profiles(*releases):
    return {"releases": list(releases),
            "pooled": {s: {"n": 1, "never": 0.5, "q": [float(i) for i in range(21)]}
                       for s in mc.STATES}}


def test_states_and_profiles():
    assert mc.state({"percent_complete": 100}) is None
    assert mc.state({"percent_complete": 50, "status": "In Review"}) == "in_review"
    assert mc.state({"percent_complete": 50, "status": "In Progress"}) == "started"
    assert mc.state({"percent_complete": 0}) == "not_started"
    p = mc.profile([None, 1.0, 2.0, 3.0])
    assert p["never"] == 0.25 and p["q"][0] == 1.0 and p["q"][-1] == 3.0 and p["q"][10] == 2.0
    assert mc.profile([]) is None and mc.profile([None])["never"] == 1.0


def test_one_release_per_run_moves_every_task_together():
    tasks = [{"task_id": f"T{i}", "percent_complete": 0} for i in range(5)]
    r = mc.simulate(tasks, 7, _profiles({"not_started": FAST}, {"not_started": NEVER}),
                    runs=2000)
    # all five or none: the drawn release decides for the whole run
    assert r["counts"][1:5] == [0, 0, 0, 0] and 0.4 < r["chance_all"] < 0.6
    assert r["p50_count"] in (0, 5) and r["p80_count"] == 0 and r["p80_days"] is None
    assert mc.simulate(tasks, 7, _profiles({"not_started": FAST}), runs=50) == mc.simulate(
        tasks, 7, _profiles({"not_started": FAST}), runs=50)  # seeded


def test_a_task_waits_for_what_blocks_it_and_pit_splits_ties():
    tasks = [{"task_id": "A", "percent_complete": 0},
             {"task_id": "B", "percent_complete": 0, "deps": ["A"]},
             {"task_id": "C", "percent_complete": 100}]
    slow = {"n": 1, "never": 0.0, "q": [10.0] * 21}
    r = mc.simulate([tasks[1], tasks[0], tasks[2]], 7,
                    _profiles({"not_started": slow}), runs=100)
    assert r["open"] == 2 and r["done"] == 1 and r["counts"] == [100, 0, 0]
    r2 = mc.simulate(tasks, 12, _profiles({"not_started": slow}), runs=100)
    assert r2["counts"] == [0, 0, 100] and r2["p50_days"] == 10.0
    assert mc.pit(r2, 2) == 0.5 and mc.pit(r2, 0) == 0.0 and mc.pit(r, 0) == 0.5


def _releases(n=10):
    docs = []
    for v in range(n):  # a release a month, 4 open tasks each; the started ones get done
        day = date(2019, 1 + v, 28)
        version = {"id": str(v), "name": f"1.{v}", "released": True,
                   "releaseDate": day.isoformat()}
        for i in range(4):
            started = i < 2
            docs.append(doc(f"R{v}-{i}", created=f"2019-{1 + v:02d}-01", fix=(version,),
                            status="In Progress" if started else "Open",
                            resolution="Fixed" if started else None,
                            resolved_on=f"2019-{1 + v:02d}-20" if started else None))
    cov = coverage.Coverage()
    for d in docs:
        cov.add("C", d)
    return ReplayTracker(list(cov.releases.values()),
                         [h for hs in cov.issues.values() for h in hs])


def test_the_evaluation_fits_on_early_releases_and_scores_late_ones(monkeypatch):
    monkeypatch.setattr(schedule, "MIN_OPEN", 4)
    monkeypatch.setattr(schedule, "RECENT", 5)
    tracker = _releases()
    rels = schedule.releases_at(tracker, 14)
    train, test = schedule.split(rels)
    assert len(train) == 7 and len(test) == 3
    assert train[-1]["release"].release_date < test[0]["release"].release_date
    prof = schedule.profiles(tracker, schedule.recent(train))
    assert len(prof["releases"]) == 5 and prof["pooled"]["started"]["never"] == 0.0
    assert prof["pooled"]["not_started"]["never"] == 1.0
    res = schedule.evaluate_k(tracker, 14, runs=200)
    # the started half is done, the rest never: every release lands exactly on its forecast
    assert all(r["actual"] == 2 and r["p50"] == 2 and r["p80"] == 2 for r in res["rows"])
    assert res["summary"]["within_p80"] == 1.0 and res["summary"]["within_p50"] == 1.0


def test_first_resolution_after_t_and_nothing_after_t_changes_the_forecast():
    tracker, release = _tracker()
    h = next(h for hs in tracker.issues.values() for h in hs if h.key == "A-3")
    assert schedule.first_resolved_after(h, T) is None  # resolved before T
    pid = portfolio_id(release, 14)
    tasks = tracker.get_portfolio_status(pid)["projects"][0]["tasks"]
    prof = _profiles({"not_started": FAST})
    before = mc.simulate(tasks, 15, prof, runs=200)
    rnd = random.Random(3)
    for _ in range(5):
        changed = ReplayTracker([release], [_after_t(h, rnd) for hs in tracker.issues.values()
                                            for h in hs])
        again = changed.get_portfolio_status(pid)["projects"][0]["tasks"]
        assert mc.simulate(again, 15, prof, runs=200) == before
