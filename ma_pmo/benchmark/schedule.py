"""`ma-pmo benchmark schedule DIR`: the probabilistic burn-up, measured as the product runs it.

Roadmap 16, step 1, docs/SCHEDULE-EVAL.md (model, method and criteria fixed before the first
run). Releases with at least 20 tasks open at T = release date - k are split by date: profiles
come from the earliest 70%, and the latest 30% are forecast with `agents/schedule_mc.simulate`,
the function the project page calls. The outcome is how many of the tasks open at T were resolved
a day after the release date.
"""
from __future__ import annotations

import time
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from ma_pmo.agents import schedule_mc as mc
from ma_pmo.benchmark.history import GRACE, IssueHistory
from ma_pmo.benchmark.replay import ReplayTracker, as_of, portfolio_id

KS = (14, 28)
MIN_OPEN = 20
TRAIN_SHARE = 0.7
# profiles from only the latest training releases: tasks resolved more slowly in later years,
# picked on the training releases alone after the first run (docs/SCHEDULE-EVAL.md)
RECENT = 200
LOW, HIGH = 0.2, 0.5  # PIT at or above: within P80, within P50
TARGETS = {"p80": (0.75, 0.85), "p50": (0.40, 0.60)}


def first_resolved_after(h: IssueHistory, t: datetime) -> datetime | None:
    """The first moment after T at which the issue is resolved, from the resolution history."""
    times = sorted({at for at, _ in h.resolution_changes if at > t})
    for at in times:
        if h.resolved_at(at + timedelta(seconds=1)):
            return at
    if h.resolved is not None and h.resolved > t and h.resolved_at(datetime.max):
        return h.resolved
    return None


def releases_at(tracker: ReplayTracker, k: int) -> list[dict[str, Any]]:
    """Usable releases at k, in date order, with their project as the tracker shows it at T."""
    out = []
    for ref, release in sorted(tracker.releases.items(),
                               key=lambda kv: (kv[1].release_date, kv[0])):
        pid = portfolio_id(release, k)
        projects = tracker.get_portfolio_status(pid).get("projects") or []
        if not projects:
            continue
        tasks = projects[0]["tasks"]
        open_ids = {t["task_id"] for t in tasks if mc.state(t) is not None}
        if len(open_ids) < MIN_OPEN:
            continue
        out.append({"ref": ref, "collection": release.collection, "release": release,
                    "t": as_of(release.release_date - timedelta(days=k)), "tasks": tasks,
                    "open": open_ids})
    return out


def split(rels: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    cut = int(len(rels) * TRAIN_SHARE)
    return rels[:cut], rels[cut:]


def recent(train: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The training releases the profiles come from: the latest `RECENT` (date order)."""
    return train[-RECENT:] if RECENT else train


def _issues(tracker: ReplayTracker, rel: dict[str, Any]) -> dict[str, IssueHistory]:
    return {h.key: h for h in tracker.issues[rel["ref"]] if h.key in rel["open"]}


def _days(tracker: ReplayTracker, rel: dict[str, Any]) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for key, h in _issues(tracker, rel).items():
        at = first_resolved_after(h, rel["t"])
        out[key] = None if at is None else (at - rel["t"]).total_seconds() / 86400
    return out


def profiles(tracker: ReplayTracker, train: list[dict[str, Any]]) -> dict[str, Any]:
    pooled: dict[str, list[float | None]] = defaultdict(list)
    releases = []
    for rel in train:
        days = _days(tracker, rel)
        by: dict[str, list[float | None]] = defaultdict(list)
        for t in rel["tasks"]:
            st = mc.state(t)
            if st is not None and t["task_id"] in days:
                by[st].append(days[t["task_id"]])
        for st, d in by.items():
            pooled[st] += d
        releases.append({st: mc.profile(by[st]) for st in mc.STATES if by.get(st)})
    return {"releases": releases,
            "pooled": {st: mc.profile(pooled[st]) or {"n": 0, "never": 1.0, "q": None}
                       for st in mc.STATES}}


def fit(tracker: ReplayTracker, ks: tuple[int, ...] = KS,
        data_manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    """`ma-pmo benchmark fit-schedule`: profiles from the training releases at each k."""
    sets, info = {}, {}
    for k in ks:
        train, test = split(releases_at(tracker, k))
        sets[str(k)] = profiles(tracker, recent(train))
        info[str(k)] = {"train": len(train), "profiled": len(recent(train)),
                        "profiled_from": recent(train)[0]["release"].release_date.isoformat()
                        if train else None, "test": len(test),
                        "train_until": train[-1]["release"].release_date.isoformat()
                        if train else None}
    return {"format": mc.FORMAT, "states": list(mc.STATES), "points": mc.POINTS,
            "meta": {"releases": info, "data": data_manifest or {},
                     "source": "Public Jira Dataset (Montgomery, Lueders, Maalej, MSR 2022), "
                               "CC BY 4.0",
                     "evaluation": "docs/SCHEDULE-EVAL.md"},
            "sets": sets}


def _due(rel: dict[str, Any]) -> datetime:
    return datetime.combine(rel["release"].release_date, datetime.min.time()) + GRACE


def evaluate_k(tracker: ReplayTracker, k: int, runs: int = mc.RUNS) -> dict[str, Any]:
    train, test = split(releases_at(tracker, k))
    prof = profiles(tracker, recent(train))
    rows = []
    for rel in test:
        due = _due(rel)
        horizon = (due - rel["t"]).total_seconds() / 86400
        started = time.perf_counter()
        r = mc.simulate(rel["tasks"], horizon, prof, runs=runs)
        seconds = time.perf_counter() - started
        issues = _issues(tracker, rel)
        actual = sum(1 for h in issues.values() if h.resolved_at(due))
        p = mc.pit(r, actual)
        rows.append({"release": "/".join(rel["ref"]), "collection": rel["collection"],
                     "open": r["open"], "actual": actual, "p50": r["p50_count"],
                     "p80": r["p80_count"], "pit": round(p, 4), "chance_all": r["chance_all"],
                     "all_done": actual == r["open"], "seconds": round(seconds, 3)})
    return {"k": k, "train": len(train), "test": len(test), "rows": rows,
            "summary": summarize(rows)}


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    if not n:
        return {"n": 0}
    within80 = sum(r["pit"] >= LOW for r in rows) / n
    within50 = sum(r["pit"] >= HIGH for r in rows) / n
    chance = sum(r["chance_all"] for r in rows) / n
    observed = sum(r["all_done"] for r in rows) / n
    brier = sum((r["chance_all"] - r["all_done"]) ** 2 for r in rows) / n
    return {"n": n, "within_p80": round(within80, 4), "within_p50": round(within50, 4),
            "mean_chance_all": round(chance, 4), "all_done": round(observed, 4),
            "brier_all": round(brier, 4),
            "mean_seconds": round(sum(r["seconds"] for r in rows) / n, 3)}


def evaluate(tracker: ReplayTracker, ks: tuple[int, ...] = KS) -> dict[str, Any]:
    out = {str(k): evaluate_k(tracker, k) for k in ks}
    main = out[str(ks[0])]["summary"]
    crit = {"p80": main.get("within_p80"), "p50": main.get("within_p50")}
    ok = {c: v is not None and TARGETS[c][0] <= v <= TARGETS[c][1] for c, v in crit.items()}
    by_collection: dict[str, dict[str, Any]] = {}
    for k, res in out.items():
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in res["rows"]:
            groups[r["collection"]].append(r)
        by_collection[k] = {c: summarize(rs) for c, rs in sorted(groups.items())}
    return {"by_k": out, "by_collection": by_collection,
            "criteria": {c: {"value": crit[c], "target": TARGETS[c], "pass": ok[c]} for c in crit},
            "adopted": all(ok.values()), "as_of": date.today().isoformat()}


def _pct(v: float | None) -> str:
    return "-" if v is None else f"{v * 100:.1f}%"


def to_markdown(r: dict[str, Any]) -> str:
    lines = ["| k | train | test | within P80 | within P50 | mean chance all | all done "
             "| Brier (all) | s per forecast |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k, res in r["by_k"].items():
        s = res["summary"]
        lines.append(f"| {k} | {res['train']} | {res['test']} | {_pct(s.get('within_p80'))} "
                     f"| {_pct(s.get('within_p50'))} | {_pct(s.get('mean_chance_all'))} "
                     f"| {_pct(s.get('all_done'))} | {s.get('brier_all')} "
                     f"| {s.get('mean_seconds')} |")
    for k, groups in r["by_collection"].items():
        lines += ["", f"By collection, k = {k}:", "",
                  "| collection | releases | within P80 | within P50 |", "|---|---:|---:|---:|"]
        lines += [f"| {c} | {s['n']} | {_pct(s['within_p80'])} | {_pct(s['within_p50'])} |"
                  for c, s in groups.items()]
    lines += ["", "| criterion | value | target | pass |", "|---|---:|---|---|"]
    for c, v in r["criteria"].items():
        lo, hi = v["target"]
        lines.append(f"| releases within {c.upper()} (k = 14) | {_pct(v['value'])} "
                     f"| {lo * 100:.0f}–{hi * 100:.0f}% | {'yes' if v['pass'] else '**no**'} |")
    lines += ["", f"Adopted: {'yes' if r['adopted'] else 'no'}"]
    return "\n".join(lines)
