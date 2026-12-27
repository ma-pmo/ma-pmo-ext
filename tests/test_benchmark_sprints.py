# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Roadmap 13, step 3: sprints replayed at T, and features that cannot see past T
(docs/SPRINT-EVAL.md, criterion 4)."""
from __future__ import annotations

import copy
from datetime import datetime

from ma_pmo.agents.sprint_features import NAMES, task_features
from ma_pmo.benchmark.prepare import from_record
from ma_pmo.benchmark.sprint_eval import rows_for
from ma_pmo.benchmark.sprints import SprintIssue, SprintReplayTracker, as_sprint, sprint_record

S1 = {"id": "1", "rapidViewId": "9", "state": "CLOSED", "startDate": "2020-01-01T09:00:00.000Z",
      "endDate": "2020-01-15T09:00:00.000Z", "completeDate": "2020-01-15T10:00:00.000Z"}
S2 = {"id": "2", "rapidViewId": "9", "state": "CLOSED", "startDate": "2020-01-15T11:00:00.000Z",
      "endDate": "2020-01-29T11:00:00.000Z", "completeDate": "2020-01-29T12:00:00.000Z"}
T = datetime(2020, 1, 22, 11)  # halfway through sprint 2


def item(field, frm=None, to=None, frm_s=None, to_s=None):
    return {"field": field, "from": frm, "to": to, "fromString": frm_s, "toString": to_s}


def doc(key, sprints, *, created="2019-12-20", status="Open", history=(), resolved_on=None,
        resolution=None, assignee="u1"):
    return {
        "key": key,
        "fields": {
            "project": {"key": "P"}, "created": f"{created}T00:00:00.000+0000",
            "resolutiondate": f"{resolved_on}T00:00:00.000+0000" if resolved_on else None,
            "fixVersions": [], "versions": [], "status": {"name": status},
            "resolution": {"name": resolution} if resolution else None,
            "priority": {"name": "Major"}, "assignee": {"key": assignee},
            "issuetype": {"name": "Story"}, "customfield_10020": list(sprints),
        },
        "changelog": {"total": len(history), "histories": [
            {"created": f"{when}.000+0000", "items": items} for when, items in history]},
    }


def base_docs():
    return [
        # carried over from sprint 1, in progress since the 16th, 3 points
        doc("A-1", [S1, S2], status="In Progress", history=[
            ("2020-01-02T00:00:00", [item("Sprint", "", "1"), item("Story Points", to_s="3")]),
            ("2020-01-15T10:00:00", [item("Sprint", "1", "1, 2")]),
            ("2020-01-16T00:00:00", [item("status", frm_s="Open", to_s="In Progress")])]),
        # done in sprint 1
        doc("A-2", [S1], status="Closed", resolution="Fixed", resolved_on="2020-01-10", history=[
            ("2020-01-02T00:00:00", [item("Sprint", "", "1")]),
            ("2020-01-10T00:00:00", [item("status", frm_s="Open", to_s="Closed"),
                                     item("resolution", to_s="Fixed")])]),
        # in sprint 2 from the start, not started
        *[doc(f"B-{i}", [S2], history=[("2020-01-15T10:30:00", [item("Sprint", "", "2")])])
          for i in range(5)],
        # resolved in sprint 2 before T
        doc("C-1", [S2], status="Closed", resolution="Fixed", resolved_on="2020-01-20", history=[
            ("2020-01-15T10:30:00", [item("Sprint", "", "2")]),
            ("2020-01-20T00:00:00", [item("status", frm_s="Open", to_s="Closed"),
                                     item("resolution", to_s="Fixed")])]),
    ]


def tracker(docs):
    found: dict = {}
    recs = [r for d in docs if (r := sprint_record("C", d, found))]
    sprints = [s for meta in found.values() if (s := as_sprint(meta | {"collection": "C"}))]
    return SprintReplayTracker(sprints, [SprintIssue(r, from_record(r)) for r in recs])


def view(tr):
    status = tr.get_sprint_status("C", "2", T)
    return status, task_features(status, T)


def test_sprint_status_at_t():
    status, feats = view(tracker(base_docs()))
    assert status["sprint"]["board_history"] == [0.5]  # A-1 carried over, A-2 done
    tasks = {t["task_id"]: t for t in status["tasks"]}
    assert set(tasks) == {"A-1", "C-1", *(f"B-{i}" for i in range(5))}
    assert tasks["A-1"]["sprints_before"] == 1 and tasks["A-1"]["story_points"] == 3.0
    assert tasks["A-1"]["percent_complete"] == 50 and tasks["C-1"]["percent_complete"] == 100
    assert set(feats) == {"A-1", *(f"B-{i}" for i in range(5))}
    a = feats["A-1"]
    assert set(a) == set(NAMES)
    assert a["elapsed_share"] == 0.5 and a["sprint_open"] == 6 and a["sprint_open_points"] == 3
    assert a["sprint_done_share"] == 1 / 7 and a["board_prior_completion_rate"] == 0.5
    assert a["since_status_days"] == 6 and a["assignee_load"] == 6


def test_nothing_after_t_changes_the_sprint_or_its_features():
    before = view(tracker(base_docs()))
    docs = copy.deepcopy(base_docs())
    later = "2020-01-25T00:00:00"
    docs[0]["changelog"]["histories"].append({"created": f"{later}.000+0000", "items": [
        item("status", frm_s="In Progress", to_s="Closed"), item("resolution", to_s="Fixed"),
        item("Story Points", frm_s="3", to_s="8"), item("assignee", frm="u1", to="u2")]})
    docs[0]["fields"].update(status={"name": "Closed"}, resolution={"name": "Fixed"},
                             assignee={"key": "u2"})
    docs[2]["changelog"]["histories"].append({"created": f"{later}.000+0000",
                                              "items": [item("Sprint", "2", "")]})
    docs[2]["fields"]["customfield_10020"] = []
    docs.append(doc("D-1", [S2], created="2020-01-24"))  # created after T
    docs.append(doc("E-1", [S2], history=[(later, [item("Sprint", "", "2")])]))  # added after T
    assert view(tracker(docs)) == before


def test_rows_label_done_at_completion():
    docs = base_docs()
    docs[3]["fields"].update(status={"name": "Closed"}, resolution={"name": "Fixed"},
                             resolutiondate="2020-01-28T00:00:00.000+0000")
    docs[3]["changelog"]["histories"].append({"created": "2020-01-28T00:00:00.000+0000",
                                              "items": [item("resolution", to_s="Fixed")]})
    tr = tracker(docs)
    s2 = tr.sprints[("C", "2")]
    assert tr.kept(s2)
    rows = [r for r in rows_for(tr, s2) if r.f == 0.5]
    assert {r.key: r.label for r in rows} == {"A-1": 0, "B-0": 0, "B-1": 1, "B-2": 0,
                                              "B-3": 0, "B-4": 0}
