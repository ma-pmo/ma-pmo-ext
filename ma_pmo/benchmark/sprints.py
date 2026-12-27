# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Sprints of the Public Jira Dataset, as a tracker showed them on a day T (roadmap 13, step 3).

    ma-pmo benchmark prepare-sprints DUMP --out sprint-data
    tracker = SprintReplayTracker.load("sprint-data")
    tracker.get_sprint_status(collection, sprint_id, t)

`prepare-sprints` writes to DIR (never commit or publish it):

- `sprints.jsonl`: one closed sprint per line: collection, id, board (`rapidViewId`), state
  and dates;
- `issues.jsonl.gz`: every issue that was ever in a sprint: its history (as `prepare` writes
  it), its current sprints, its sprint changes and its story-point changes;
- `manifest.json`: the dump's name and size, counts, and the MA-PMO version.

Sprint names and goals are free text people wrote; they are not read. Assignee ids stay in this
local folder, where they are used only to count each assignee's tasks.

`get_sprint_status` returns the sprint in the shape the product reads from a tracker
(`agents/sprint_features.py`), built only from what was known at T:

- tasks: issues created by T that list the sprint at T, resolved ones included;
- task status, type, priority, assignee, created, status changed: `IssueHistory.snapshot(T)`;
- task progress: 100 if resolved at T, 50 if started, else 0;
- task story points: the last story-point value set by T;
- task `sprints_before`: other sprints the issue lists at T that were completed by T (Jira's
  `closedSprints`);
- board history: the board's last 10 sprints completed by T; for each, the share of the issues
  listing it at T that were resolved at its completion.

tests/test_benchmark_sprints.py checks that changing anything after T changes nothing it shows.
"""
from __future__ import annotations

import gzip
import json
import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from ma_pmo import __version__
from ma_pmo.benchmark.history import NOT_STARTED, IssueHistory, issue_history, parse_time
from ma_pmo.benchmark.prepare import from_record, to_record

SPRINT = re.compile(r"Sprint@\w+\[(?P<body>.*)\]$", re.S)
KEEP = ("id", "rapidViewId", "state", "startDate", "endDate", "completeDate", "activatedDate")
BOARD_HISTORY = 10  # past sprints of the board the product reads
MIN_ISSUES = 5  # tasks a sprint needs at its start to be measured
MEMBERSHIP_SLACK = timedelta(minutes=10)  # Jira moves unfinished issues on completion


def sprint_meta(value: Any) -> dict[str, str | None] | None:
    """Id, board, state and dates of one sprint value; its name and goal are not read."""
    if isinstance(value, dict):
        raw = {k: value.get(k) for k in KEEP}
    else:
        m = SPRINT.search(str(value))
        if not m:
            return None
        raw = {}
        for part in re.split(r",(?=\w+=)", m.group("body")):
            key, _, val = part.partition("=")
            if key in KEEP:
                raw[key] = None if val in ("<null>", "") else val
    if not raw.get("id"):
        return None
    return {k: (str(raw[k]) if raw.get(k) is not None else None) for k in KEEP}


def _ids(text: str | None) -> list[str]:
    return [s.strip() for s in (text or "").split(",") if s.strip()]


def sprint_record(collection: str, doc: dict[str, Any],
                  found: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any] | None:
    """The issue's history with its sprint and story-point changes, or None if it was never in a
    sprint. Sprints it lists are added to `found`."""
    fields = doc.get("fields")
    if not fields:
        return None
    current: list[str] = []
    for v in fields.values():
        if isinstance(v, list) and v and ("Sprint@" in str(v[0]) or
                                          (isinstance(v[0], dict) and "rapidViewId" in v[0])):
            for s in v:
                meta = sprint_meta(s)
                if meta and meta["id"]:
                    current.append(meta["id"])
                    found.setdefault((collection, meta["id"]), meta)
            break
    changes, points = [], []
    for h in (doc.get("changelog") or {}).get("histories") or []:
        at = h.get("created")
        for it in h.get("items") or []:
            name = (it.get("field") or "").lower()
            if name == "sprint":
                changes.append([at, _ids(it.get("from")), _ids(it.get("to"))])
            elif name in ("story points", "story point estimate"):
                points.append([at, it.get("fromString"), it.get("toString")])
    if not current and not changes:
        return None
    hist = issue_history(collection, doc)
    if hist is None:
        return None
    rec = to_record(hist)
    rec.update(sprints_now=current, sprint_changes=sorted(changes, key=lambda c: c[0] or ""),
               story_point_changes=sorted(points, key=lambda c: c[0] or ""))
    return rec


def prepare_sprints(documents: Iterator[tuple[str, dict[str, Any]]], out: Path,
                    source: dict[str, Any] | None = None) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    found: dict[tuple[str, str], dict[str, Any]] = {}
    n = 0
    with gzip.open(out / "issues.jsonl.gz", "wt", encoding="utf-8") as f:
        for collection, doc in documents:
            rec = sprint_record(collection, doc, found)
            if rec is not None:
                f.write(json.dumps(rec) + "\n")
                n += 1
    closed = [s | {"collection": c} for (c, _), s in found.items()
              if s.get("state") == "CLOSED" and parse_time(s.get("startDate"))
              and parse_time(s.get("completeDate"))]
    with open(out / "sprints.jsonl", "w", encoding="utf-8") as f:
        for s in sorted(closed, key=lambda s: (s["collection"], int(s["id"]))):
            f.write(json.dumps(s) + "\n")
    manifest = {"ma_pmo": __version__, "issues": n, "closed_sprints": len(closed),
                "source": source or {}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def _when(at: str | None) -> datetime | None:
    return parse_time(at) if at else None


@dataclass
class SprintIssue:
    rec: dict[str, Any]
    history: IssueHistory

    def membership(self, t: datetime) -> set[str]:
        """The sprints the issue listed at t: its current ones with later changes undone."""
        for at, before, _ in self.rec["sprint_changes"]:
            when = _when(at)
            if when and when > t:
                return set(before)
        return set(self.rec["sprints_now"])

    def points(self, t: datetime) -> float | None:
        value = None
        for at, before, after in self.rec["story_point_changes"]:
            when = _when(at)
            if when is None:
                continue
            if when > t:
                value = before if value is None else value
                break
            value = after
        try:
            return float(value) if value not in (None, "") else None
        except ValueError:
            return None


@dataclass(frozen=True)
class Sprint:
    collection: str
    id: str
    board: str | None
    start: datetime
    end: datetime
    complete: datetime

    @property
    def length_days(self) -> float:
        return (self.end - self.start).total_seconds() / 86400

    def at(self, f: float) -> datetime:
        return self.start + (self.end - self.start) * f


def as_sprint(s: dict[str, Any]) -> Sprint | None:
    start, complete = _when(s.get("startDate")), _when(s.get("completeDate"))
    if start is None or complete is None:
        return None
    end = _when(s.get("endDate")) or start
    return Sprint(s["collection"], s["id"], s.get("rapidViewId"), start, end, complete)


class SprintReplayTracker:
    def __init__(self, sprints: list[Sprint], issues: list[SprintIssue]):
        self.sprints = {(s.collection, s.id): s for s in sprints}
        self.by_sprint: dict[tuple[str, str], list[SprintIssue]] = defaultdict(list)
        seen: set[tuple[str, str]] = set()
        for i in issues:
            ref = (i.rec["collection"], i.rec["key"])
            if ref in seen:  # the dump holds a few issues twice
                continue
            seen.add(ref)
            ever = set(i.rec["sprints_now"]) | {
                s for _, b, a in i.rec["sprint_changes"] for s in b + a}
            for sid in ever:
                self.by_sprint[(i.rec["collection"], sid)].append(i)
        self.by_board: dict[tuple[str, str], list[Sprint]] = defaultdict(list)
        for s in sprints:
            if s.board:
                self.by_board[(s.collection, s.board)].append(s)
        for v in self.by_board.values():
            v.sort(key=lambda s: s.complete)

    @classmethod
    def load(cls, data: str | Path) -> SprintReplayTracker:
        data = Path(data)
        sprints = [s for line in open(data / "sprints.jsonl", encoding="utf-8")
                   if (s := as_sprint(json.loads(line)))]
        issues = []
        with gzip.open(data / "issues.jsonl.gz", "rt", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                issues.append(SprintIssue(rec, from_record(rec)))
        return cls(sprints, issues)

    def _in_sprint(self, s: Sprint, t: datetime) -> list[SprintIssue]:
        return [i for i in self.by_sprint.get((s.collection, s.id), [])
                if i.history.created <= t and s.id in i.membership(t)]

    def board_history(self, s: Sprint, t: datetime) -> list[float]:
        """For the board's last `BOARD_HISTORY` sprints completed by t (this one excluded), the
        share of the issues listing them at t that were resolved at their completion."""
        if not s.board:
            return []
        rates = []
        for p in reversed(self.by_board[(s.collection, s.board)]):
            if p.id == s.id or p.complete > t:
                continue
            listed = self._in_sprint(p, t)
            if listed:
                rates.append(sum(i.history.resolved_at(p.complete) for i in listed) / len(listed))
            if len(rates) == BOARD_HISTORY:
                break
        return rates

    def get_sprint_status(self, collection: str, sprint_id: str, t: datetime
                          ) -> dict[str, Any] | None:
        """The sprint as a tracker showed it at t, in the product's shape."""
        s = self.sprints.get((collection, sprint_id))
        if s is None or s.start > t:
            return None
        def closed(sid: str) -> bool:
            p = self.sprints.get((collection, sid))
            return p is not None and p.complete <= t

        tasks = []
        for i in self._in_sprint(s, t):
            snap = i.history.snapshot(t)
            if snap is None:
                continue
            resolved = i.history.resolved_at(t)
            pts = i.points(t)
            tasks.append({
                "task_id": i.history.key, "status": snap["status"], "type": snap["type"],
                "priority": snap["priority"], "assignee": snap["assignee"] or None,
                "created": snap["created"], "status_changed": snap["status_changed"],
                "percent_complete": 100 if resolved else
                50 if snap["status"] not in NOT_STARTED else 0,
                "story_points": pts,
                "sprints_before": sum(closed(sid) for sid in i.membership(t) - {s.id}),
            })
        return {"sprint": {"id": s.id, "board": s.board, "start": s.start.isoformat(),
                           "end": s.end.isoformat(),
                           "board_history": self.board_history(s, t)},
                "tasks": sorted(tasks, key=lambda x: x["task_id"])}

    def outcome(self, s: Sprint, key: str) -> int | None:
        """1 if the issue was resolved at completion and still in the sprint just before it."""
        for i in self.by_sprint.get((s.collection, s.id), []):
            if i.history.key == key:
                if s.id not in i.membership(s.complete - MEMBERSHIP_SLACK):
                    return 0
                return int(i.history.resolved_at(s.complete))
        return None

    def kept(self, s: Sprint) -> bool:
        """The measured sprints: 1 to 42 days long, completed at most 14 days after their end,
        with at least `MIN_ISSUES` unresolved issues at the start."""
        if not (1 <= s.length_days <= 42) or s.complete < s.start \
                or s.complete - s.end > timedelta(days=14):
            return False
        return sum(not i.history.resolved_at(s.start)
                   for i in self._in_sprint(s, s.start)) >= MIN_ISSUES
