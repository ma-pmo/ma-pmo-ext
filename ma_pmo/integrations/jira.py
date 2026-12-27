# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Jira Cloud tracker — builds the portfolio status agents read from real Jira issues.

Each Jira project key in `JIRA_PROJECT_KEYS` becomes one MA-PMO project and its issues
become tasks. Mapping:

| MA-PMO              | Jira                                                              |
|---------------------|-------------------------------------------------------------------|
| task effort (hours) | original time estimate, else story points × 8, else 8             |
| task progress (%)   | status category: done = 100, in progress = time-tracking % or 50  |
| task dependencies   | "is blocked by" issue links                                      |
| planned start       | earliest issue creation date                                      |
| planned finish      | latest due date of unfinished issues (else latest due date)       |
| deadline            | latest due date in the project                                    |
| status color        | red: overdue unfinished issues · amber: blocked issues · green    |

Tasks also carry their status, type, priority, assignee, creation date, the date their status
category last changed and whether they have an original estimate, for A4's learned scorer
(`agents/risk_features.py`, off unless `MA_PMO_A4_MODEL` is set).

Uses the Jira Cloud REST API v3 (`/rest/api/3/search/jql`) with basic auth
(account email + API token).

`get_active_sprint(project_key)` reads the project's scrum board through the Jira Software Agile
API (`/rest/agile/1.0`) for the sprint forecast (`agents/sprint_model.py`, off unless
`MA_PMO_SPRINT_MODEL` is set): the active sprint's issues, with story points
(`JIRA_STORY_POINTS_FIELD`) and the sprints each was in before (`closedSprints`), and for the
board's last 10 closed sprints, the share of their issues resolved by the sprint's completion.
That is 3 to 13 requests, one per page of issues.
"""
from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

import httpx

from ma_pmo.core.config import Settings
from ma_pmo.integrations.mapping import HOURS_PER_POINT, IssueRecord, build_project

_FIELDS = [
    "summary", "status", "duedate", "created", "timeoriginalestimate",
    "issuelinks", "project", "components", "aggregateprogress",
    # for A4's learned scorer (agents/risk_features.py), no extra calls
    "assignee", "priority", "issuetype", "statuscategorychangedate",
    # logged time, for CPI and EAC (agents/evm.py, cost)
    "timespent",
]
_MAX_ISSUES = 1000
_SPRINT_FIELDS = ["status", "issuetype", "priority", "assignee", "created",
                  "statuscategorychangedate", "closedSprints"]
_BOARD_HISTORY = 10  # as the benchmark (benchmark/sprints.py)


def utc(value: Any) -> datetime | None:
    """A Jira time (`…Z`, `…+0000` or `…+10:00`) as a naive UTC datetime."""
    if not value:
        return None
    text = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", str(value).replace("Z", "+00:00"))
    try:
        t = datetime.fromisoformat(text)
    except ValueError:
        return None
    return t.astimezone(UTC).replace(tzinfo=None) if t.tzinfo else t


class JiraTracker:
    name = "jira"

    def __init__(self, base_url: str, email: str, api_token: str, project_keys: list[str], *,
                 story_points_field: str = "", timeout: float = 10.0,
                 client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.project_keys = project_keys
        self.story_points_field = story_points_field
        self.client = client or httpx.Client(timeout=timeout, auth=(email, api_token))

    @classmethod
    def from_settings(cls, settings: Settings) -> JiraTracker:
        keys = [k.strip() for k in settings.jira_project_keys.split(",") if k.strip()]
        return cls(
            settings.jira_base_url, settings.jira_email, settings.jira_api_token, keys,
            story_points_field=settings.jira_story_points_field,
            timeout=max(settings.integration_timeout_sec, 10.0),
        )

    # ── IssueTrackerConnector ─────────────────────────────────────
    def get_portfolio_status(self, portfolio_id: str) -> dict:
        projects = [self._project(key, self._issues(key)) for key in self.project_keys]
        return {
            "portfolio_id": portfolio_id,
            "name": f"Jira · {', '.join(self.project_keys)}",
            "period": "",
            "found": True,
            "projects": projects,
        }

    def get_active_sprint(self, project_key: str) -> dict[str, Any] | None:
        """The project's active sprint in the shape `agents/sprint_features.py` reads, or None
        when the project has no scrum board or no active sprint."""
        if project_key not in self.project_keys:
            return None
        boards = self._agile("/board", {"projectKeyOrId": project_key, "type": "scrum"})
        if not boards:
            return None
        board = boards[0]["id"]
        active = self._agile(f"/board/{board}/sprint", {"state": "active"})
        if not active:
            return None
        sprint = active[0]
        fields = list(_SPRINT_FIELDS)
        if self.story_points_field:
            fields.append(self.story_points_field)
        issues = self._agile(f"/sprint/{sprint['id']}/issue", {"fields": ",".join(fields)},
                             key="issues")
        closed = [s for s in self._agile(f"/board/{board}/sprint", {"state": "closed"})
                  if utc(s.get("completeDate")) and s["id"] != sprint["id"]]
        closed.sort(key=lambda s: utc(s["completeDate"]) or datetime.min)
        history = []
        for past in reversed(closed[-_BOARD_HISTORY:]):
            done_at = utc(past["completeDate"])
            listed = self._agile(f"/sprint/{past['id']}/issue", {"fields": "resolutiondate"},
                                 key="issues")
            if listed and done_at:
                history.append(sum(1 for i in listed if (r := utc(
                    (i.get("fields") or {}).get("resolutiondate"))) and r <= done_at)
                    / len(listed))
        start, end = utc(sprint.get("startDate")), utc(sprint.get("endDate"))
        return {
            "sprint": {"id": str(sprint["id"]), "name": sprint.get("name", ""),
                       "board": str(board), "start": start.isoformat() if start else None,
                       "end": end.isoformat() if end else None, "board_history": history},
            "tasks": [self._sprint_task(i, sprint["id"]) for i in issues],
        }

    def _sprint_task(self, issue: dict[str, Any], sprint_id: Any) -> dict[str, Any]:
        f = issue.get("fields") or {}
        points = f.get(self.story_points_field) if self.story_points_field else None
        before = [s for s in f.get("closedSprints") or [] if s.get("id") != sprint_id]
        return {"task_id": issue["key"], **self._task_fields(f),
                "percent_complete": {"done": 100, "indeterminate": 50}.get(
                    str(((f.get("status") or {}).get("statusCategory") or {}).get("key")), 0),
                "story_points": float(points) if isinstance(points, int | float) else None,
                "sprints_before": len(before)}

    def _agile(self, path: str, params: dict[str, Any], key: str = "values"
               ) -> list[dict[str, Any]]:
        """Every page of an Agile API list (`startAt` / `maxResults`)."""
        out: list[dict[str, Any]] = []
        params = {**params, "maxResults": 100, "startAt": 0}
        while len(out) < _MAX_ISSUES:
            resp = self.client.get(f"{self.base_url}/rest/agile/1.0{path}", params=params)
            resp.raise_for_status()
            body = resp.json()
            page = body.get(key) or []
            out.extend(page)
            total = body.get("total")
            if not page or body.get("isLast") or (total is not None and len(out) >= total):
                break
            params["startAt"] = len(out)
        return out

    # ── REST ──────────────────────────────────────────────────────
    def _issues(self, project_key: str) -> list[dict[str, Any]]:
        fields = list(_FIELDS)
        if self.story_points_field:
            fields.append(self.story_points_field)
        params: dict[str, Any] = {
            "jql": f'project = "{project_key}" ORDER BY created ASC',
            "fields": ",".join(fields),
            "maxResults": 100,
        }
        issues: list[dict[str, Any]] = []
        while len(issues) < _MAX_ISSUES:
            resp = self.client.get(f"{self.base_url}/rest/api/3/search/jql", params=params)
            resp.raise_for_status()
            body = resp.json()
            issues.extend(body.get("issues", []))
            token = body.get("nextPageToken")
            if body.get("isLast", True) or not token:
                break
            params["nextPageToken"] = token
        return issues

    # ── mapping ───────────────────────────────────────────────────
    def _effort(self, fields: dict[str, Any]) -> float:
        seconds = fields.get("timeoriginalestimate")
        if seconds:
            return round(seconds / 3600, 1)
        points = fields.get(self.story_points_field) if self.story_points_field else None
        if isinstance(points, (int, float)) and points > 0:
            return float(points) * HOURS_PER_POINT
        return 8.0

    @staticmethod
    def _progress(fields: dict[str, Any]) -> float:
        category = ((fields.get("status") or {}).get("statusCategory") or {}).get("key")
        if category == "done":
            return 100.0
        if category == "indeterminate":
            pct = (fields.get("aggregateprogress") or {}).get("percent")
            return float(pct) if isinstance(pct, (int, float)) and pct > 0 else 50.0
        return 0.0

    @staticmethod
    def _blocked_by(fields: dict[str, Any]) -> list[str]:
        deps = []
        for link in fields.get("issuelinks") or []:
            inward = (link.get("type") or {}).get("inward", "")
            if "blocked by" in inward and link.get("inwardIssue"):
                deps.append(link["inwardIssue"]["key"])
        return deps

    def _project(self, key: str, issues: list[dict[str, Any]]) -> dict:
        records = []
        for issue in issues:
            f = issue.get("fields") or {}
            components = [c.get("name", "") for c in f.get("components") or []]
            records.append(IssueRecord(
                key=issue["key"], effort=self._effort(f), progress=self._progress(f),
                deps=self._blocked_by(f),
                created=str(f["created"])[:10] if f.get("created") else None,
                due=f.get("duedate"), skill=components[0] if components else None,
            ))
        project = build_project(key, records)
        by_key = {issue["key"]: issue.get("fields") or {} for issue in issues}
        for task in project["tasks"]:
            task.update(self._task_fields(by_key.get(task["task_id"], {})))
        return project

    @staticmethod
    def _task_fields(f: dict[str, Any]) -> dict[str, Any]:
        """What A4's learned scorer reads (`agents/risk_features.py`). Jira records when the
        status *category* last changed, not every status change: the closest it offers without
        a changelog call per issue."""
        created = str(f["created"])[:10] if f.get("created") else None
        changed = f.get("statuscategorychangedate")
        return {
            "status": ((f.get("status") or {}).get("name") or "").lower(),
            "type": ((f.get("issuetype") or {}).get("name") or "").lower(),
            "priority": ((f.get("priority") or {}).get("name") or "").lower(),
            "assignee": (f.get("assignee") or {}).get("accountId") or "",
            "created": created,
            "status_changed": str(changed)[:10] if changed else created,
            "has_estimate": f.get("timeoriginalestimate") is not None,
            "actual_hours": round(f["timespent"] / 3600, 2)
            if isinstance(f.get("timespent"), int | float) else None,
        }
