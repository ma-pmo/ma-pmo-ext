# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""How long a workspace keeps its high-volume audit records (roadmap 18 step 3).

Part of the workspace's policy document (`retention`: {kind: days}), so every change is a new,
attributed policy version. Nothing is deleted unless a workspace sets a period and someone runs
`apply` (the API or `ma-pmo retention apply`); the default keeps everything.

Only these records can age out:

- `guardrail_checks`: the guardrail log
- `communications`: the notification log
- `llm_calls`: the cost ledger (summaries and budgets for older months go with it)

Decision records, approvals, policy versions and runs are never deleted here: they are what the
evidence pack and the decision log stand on. No period can be shorter than MIN_DAYS, so the
guardrail log covers at least six months (the EU AI Act asks deployers of high-risk systems to
keep logs for at least that long, Art. 26(6); this is a floor, not legal advice).
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select

from ma_pmo.core.i18n import tr
from ma_pmo.db.models import Communication, GuardrailCheck, LlmCall
from ma_pmo.db.session import get_session

KINDS: dict[str, Any] = {"guardrail_checks": GuardrailCheck, "communications": Communication,
                         "llm_calls": LlmCall}
MIN_DAYS = 180


def validate(periods: dict[str, Any]) -> dict[str, int]:
    """{kind: days or None}; None or a missing kind keeps everything. ValueError otherwise."""
    out: dict[str, int] = {}
    for kind, days in periods.items():
        if kind not in KINDS:
            raise ValueError(tr(f"unknown record kind: {kind} ({', '.join(KINDS)})",
                                f"없는 기록 종류입니다: {kind} ({', '.join(KINDS)})",
                                f"未知的记录类型：{kind}（{', '.join(KINDS)}）",
                                f"記録の種類{kind}はありません（{', '.join(KINDS)}）"))
        if days is None:
            continue
        if not isinstance(days, int) or isinstance(days, bool) or days < MIN_DAYS:
            raise ValueError(tr(f"{kind}: keep at least {MIN_DAYS} days, or leave it empty",
                                f"{kind}: 최소 {MIN_DAYS}일은 보관하거나, 비워 두세요",
                                f"{kind}：至少保留 {MIN_DAYS} 天，或留空",
                                f"{kind}：{MIN_DAYS}日以上保管するか、空欄にしてください"))
        out[kind] = days
    return out


def periods() -> dict[str, int | None]:
    """The workspace's periods in force, every kind listed (None: kept for ever)."""
    from ma_pmo.core import policy

    row = policy._latest()
    chosen = (row.document if row else {}).get("retention") or {}
    return {kind: chosen.get(kind) for kind in KINDS}


def _cutoff(days: int, now: datetime | None = None) -> datetime:
    return (now or datetime.now(UTC)) - timedelta(days=days)


def due(now: datetime | None = None) -> dict[str, dict[str, Any]]:
    """What `apply` would delete now: per kind, the period, the cutoff and how many rows."""
    out: dict[str, dict[str, Any]] = {}
    with get_session() as s:
        for kind, days in periods().items():
            model = KINDS[kind]
            if days is None:
                out[kind] = {"days": None, "before": None, "rows": 0}
                continue
            cut = _cutoff(days, now)
            count = s.scalar(select(func.count(model.id)).where(model.created_at < cut)) or 0
            out[kind] = {"days": days, "before": cut.isoformat(), "rows": count}
    return out


def apply(by: str, *, dry_run: bool = False, now: datetime | None = None) -> dict[str, Any]:
    """Delete the records older than each period in this workspace, and note it in the decision
    log. With dry_run, only count them."""
    found = due(now)
    if dry_run:
        return {"dry_run": True, "kinds": found}
    deleted: dict[str, int] = {}
    with get_session() as s:
        for kind, info in found.items():
            if info["days"] is None:
                continue
            model = KINDS[kind]
            result = s.execute(delete(model).where(
                model.created_at < _cutoff(info["days"], now)))
            deleted[kind] = int(result.rowcount or 0)  # type: ignore[attr-defined]
    if any(deleted.values()):
        from ma_pmo.core import decisions

        summary = ", ".join(f"{k} {n}" for k, n in deleted.items() if n)
        decisions.by_person("retention", "retention",
                            tr(f"records past their retention deleted: {summary}",
                               f"보관 기간이 지난 기록 삭제: {summary}",
                               f"已删除超过保留期的记录：{summary}",
                               f"保管期間を過ぎた記録を削除：{summary}"),
                            by, "applied", rationale=None,
                            consequences=[{"deleted": deleted}])
    return {"dry_run": False, "kinds": {k: {**found[k], "deleted": deleted.get(k, 0)}
                                        for k in found}}
