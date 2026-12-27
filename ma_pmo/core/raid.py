# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""RAID log: risks, assumptions, issues and dependencies in one place, each with its actions
(UI/UX phase 3).

Two sources, one list:

- **found by the agents**, read fresh each time: the latest open risk A4 rated per project
  (`risk:<project>`), tasks waiting for an unfinished task (`blocked:<task>`), missed
  commitments (`commitment:<id>`) and tolerance breaches (`tolerance:<project>:<dimension>`);
- **written by people** (`manual:<id>`): any of the four kinds, usually the assumptions and
  dependencies the agents cannot see.

An item found by the agents is stored only once someone acts on it: gives it an owner, an
action or a resolution. An **action** is a commitment (core/commitments.py, kind `action`): the
owner owes it to whoever assigned it by a due date, it shows in that person's inbox, and the
due-date sweep escalates it when it is missed. That ties the flow together: the agents observe,
a person decides what to do, the action is tracked, and the reports read what happened.
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from ma_pmo.core.i18n import tr
from ma_pmo.core.times import iso

KINDS = ("risk", "assumption", "issue", "dependency")
_SEVERITY = {
    "ko": {"low": "낮음", "medium": "보통", "high": "높음", "critical": "심각"},
    "zh": {"low": "低", "medium": "中", "high": "高", "critical": "严重"},
    "ja": {"low": "低", "medium": "中", "high": "高", "critical": "重大"},
}
OPEN, CLOSED = "open", "closed"


def _found(scope: str) -> list[dict[str, Any]]:
    """What the agents' records show now, as RAID items (not stored)."""
    from ma_pmo.agents.risk_signals import compute_signals
    from ma_pmo.core import commitments, overview
    from ma_pmo.integrations.registry import get_tracker
    from ma_pmo.reports import facts as report_facts

    status = get_tracker().get_portfolio_status(scope)
    projects = {p["project_id"]: p for p in status.get("projects", [])}
    out: list[dict[str, Any]] = []
    for pid, r in overview._open_risks(scope).items():
        out.append({"key": f"risk:{pid}", "kind": "risk", "project_id": pid, "source": "risk",
                    "severity": r["severity"], "assessment": r.get("assessment"),
                    "title": tr(f"{r['severity'].capitalize()} risk on {pid}",
                                f"{pid} 위험도 "
                                f"{_SEVERITY['ko'].get(r['severity'], r['severity'])}",
                                f"{pid} 的风险："
                                f"{_SEVERITY['zh'].get(r['severity'], r['severity'])}",
                                f"{pid}のリスク："
                                f"{_SEVERITY['ja'].get(r['severity'], r['severity'])}"),
                    "detail": " · ".join(x for x in (r["signal"], r.get("mitigation")) if x),
                    "found_at": r["detected_at"]})
    for pid, project in projects.items():
        for task in compute_signals(project).blocked_tasks:
            out.append({"key": f"blocked:{task}", "kind": "issue", "project_id": pid,
                        "source": "blocked",
                        "title": tr(f"{task} is waiting for an unfinished task",
                                    f"{task}이(가) 끝나지 않은 선행 태스크를 기다림",
                                    f"{task} 正在等待未完成的前置任务",
                                    f"{task}は未完了の先行タスクを待っている"),
                        "detail": "", "found_at": None})
    for c in commitments.list_open(state=commitments.VIOLATED):
        if c["project_id"] and c["project_id"] not in projects:
            continue
        out.append({"key": f"commitment:{c['id']}", "kind": "issue",
                    "project_id": c["project_id"] or "", "source": "commitment",
                    "title": tr(f"Missed: {c['consequent']}", f"놓친 약속: {c['consequent']}",
                                f"未履行：{c['consequent']}", f"未履行：{c['consequent']}"),
                    "detail": tr(f"owed by {c['debtor']}, due {c['due'][:10]}",
                                 f"{c['debtor']}, 기한 {c['due'][:10]}",
                                 f"{c['debtor']} 负责，期限 {c['due'][:10]}",
                                 f"{c['debtor']}が担当、期限 {c['due'][:10]}"),
                    "found_at": c["violated_at"]})
    facts = report_facts.build(status, None)
    for t in facts.tolerances:
        if t.breached:
            out.append({"key": f"tolerance:{t.project_id}:{t.dimension}", "kind": "issue",
                        "project_id": t.project_id, "source": "tolerance",
                        "title": tr(f"Past the {t.dimension} tolerance ({t.value} against "
                                    f"{t.limit})",
                                    f"{t.dimension} 허용 범위 초과({t.value}, 한도 {t.limit})",
                                    f"超出 {t.dimension} 容差（{t.value}，限值 {t.limit}）",
                                    f"{t.dimension}の許容範囲を超過"
                                    f"（{t.value}、基準 {t.limit}）"),
                        "detail": "", "found_at": None})
    return out


def _as_dict(row: Any) -> dict[str, Any]:
    return {"key": row.key, "kind": row.kind, "project_id": row.project_id, "title": row.title,
            "detail": row.detail, "owner": row.owner, "status": row.status,
            "resolution": row.resolution, "actions": list(row.actions or []),
            "created_by": row.created_by, "created_at": iso(row.created_at),
            "closed_at": iso(row.closed_at)}


def _actions(ids: list[str]) -> list[dict[str, Any]]:
    from ma_pmo.core import commitments

    out = []
    for cid in ids:
        c = commitments.get(cid)
        if c:
            out.append({"id": c["id"], "text": c["consequent"], "owner": c["debtor"],
                        "due": c["due"], "state": c["state"],
                        "escalation": c["escalation"]})
    return out


def items(scope: str, status: str | None = None) -> list[dict[str, Any]]:
    """Every RAID item of the portfolio: found and written, with their actions."""
    from ma_pmo.db.models import RaidItem
    from ma_pmo.db.session import get_session

    found = {f["key"]: f for f in _found(scope)}
    with get_session() as s:
        stored = {r.key: _as_dict(r) for r in s.scalars(select(RaidItem)).all()}
    projects = {f["project_id"] for f in found.values()}
    from ma_pmo.integrations.registry import get_tracker

    projects |= {p["project_id"] for p in
                 get_tracker().get_portfolio_status(scope).get("projects", [])}
    out = []
    for key, f in found.items():
        row = stored.pop(key, None)
        merged = {**f, "owner": "", "status": OPEN, "resolution": "", "actions": [],
                  "stored": False, "cleared": False}
        if row:
            merged.update({k: row[k] for k in ("owner", "status", "resolution", "actions",
                                               "closed_at")}, stored=True)
        out.append(merged)
    for key, row in stored.items():  # written by people, or found earlier and gone since
        if row["project_id"] and row["project_id"] not in projects:
            continue
        out.append({**row, "source": "manual" if key.startswith("manual:") else
                    key.split(":", 1)[0], "stored": True,
                    "cleared": not key.startswith("manual:")})
    for item in out:
        item["actions"] = _actions(item["actions"])
    if status:
        out = [i for i in out if i["status"] == status]
    order = {k: n for n, k in enumerate(KINDS)}
    return sorted(out, key=lambda i: (i["status"] != OPEN, order.get(i["kind"], 9),
                                      i["project_id"], i["key"]))


def _stored(key: str, scope: str, by: str) -> Any:
    """The stored row for `key`, created from what the agents found if it is not stored yet.
    Call inside a session; KeyError when the key is unknown."""
    from ma_pmo.db.models import RaidItem
    from ma_pmo.db.session import get_session

    with get_session() as s:
        row = s.scalars(select(RaidItem).where(RaidItem.key == key)).first()
        if row is not None:
            return row.id
    f = next((i for i in _found(scope) if i["key"] == key), None)
    if f is None:
        raise KeyError(key)
    now = datetime.now(UTC)
    with get_session() as s:
        row = RaidItem(key=key, kind=f["kind"], project_id=f["project_id"], title=f["title"],
                       detail=f["detail"], owner="", status=OPEN, resolution="", actions=[],
                       created_by=by, created_at=now, updated_at=now)
        s.add(row)
        s.flush()
        return row.id


def add(*, kind: str, title: str, by: str, project_id: str = "", detail: str = "",
        owner: str = "") -> dict[str, Any]:
    from ma_pmo.db.models import RaidItem
    from ma_pmo.db.session import get_session

    if kind not in KINDS:
        raise ValueError(tr(f"kind must be one of {KINDS}", f"종류는 {KINDS} 중 하나여야 합니다",
                            f"kind 必须是 {KINDS} 之一",
                            f"kindは{KINDS}のいずれかにしてください"))
    if not title.strip():
        raise ValueError(tr("a title is required", "제목이 필요합니다",
                            "必须填写标题", "タイトルを入力してください"))
    now = datetime.now(UTC)
    with get_session() as s:
        row = RaidItem(key=f"manual:{uuid.uuid4().hex[:10]}", kind=kind, project_id=project_id,
                       title=title.strip(), detail=detail, owner=owner, status=OPEN,
                       resolution="", actions=[], created_by=by, created_at=now,
                       updated_at=now)
        s.add(row)
        s.flush()
        return _as_dict(row)


def act(key: str, scope: str, *, text: str, owner: str, by: str,
        due: str | None = None) -> dict[str, Any]:
    """An action on the item: a commitment the owner owes `by`, tracked and escalated."""
    from ma_pmo.core import commitments
    from ma_pmo.db.models import RaidItem
    from ma_pmo.db.session import get_session

    if not text.strip() or not owner.strip():
        raise ValueError(tr("an action needs a text and an owner",
                            "조치에는 내용과 담당자가 필요합니다",
                            "行动需要内容和负责人",
                            "アクションには内容と担当者が必要です"))
    row_id = _stored(key, scope, by)
    with get_session() as s:
        row = s.get(RaidItem, row_id)
        project = row.project_id if row is not None else ""
    made = commitments.create(kind="action", debtor=owner.strip(), creditor=by,
                              consequent=text.strip(), by=by, due=due,
                              project_id=project or None)
    with get_session() as s:
        row = s.get(RaidItem, row_id)
        if row is None:
            raise KeyError(key)
        row.actions = [*(row.actions or []), made["id"]]
        row.owner = row.owner or owner.strip()
        row.updated_at = datetime.now(UTC)
        return {**_as_dict(row), "action": made}


def close(key: str, scope: str, *, resolution: str, by: str) -> dict[str, Any]:
    from ma_pmo.db.models import RaidItem
    from ma_pmo.db.session import get_session

    if not resolution.strip():
        raise ValueError(tr("closing needs a resolution", "닫으려면 해결 내용이 필요합니다",
                            "关闭时必须填写解决结果", "クローズするには解決内容が必要です"))
    row_id = _stored(key, scope, by)
    with get_session() as s:
        row = s.get(RaidItem, row_id)
        if row is None:
            raise KeyError(key)
        row.status, row.resolution = CLOSED, resolution.strip()
        row.closed_at = row.updated_at = datetime.now(UTC)
        return _as_dict(row)
