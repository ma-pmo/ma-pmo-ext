# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Turn agent messages and approval decisions into integration `Event`s."""
from __future__ import annotations

from typing import Any

from ma_pmo.core.config import get_settings
from ma_pmo.core.i18n import tr
from ma_pmo.core.schemas.message import AgentMessage
from ma_pmo.integrations.base import Event, EventType


def _link(path: str) -> str:
    return get_settings().public_url.rstrip("/") + path


def events_from_message(message: AgentMessage, gated: bool,
                        exception: dict | None = None) -> list[Event]:
    """Events worth notifying about for one published message (may be empty)."""
    schema = message.payload.schema_
    data: dict[str, Any] = message.payload.data
    ref = message.task_ref
    edata: dict[str, Any] = {"message_id": message.message_id, **data}
    events: list[Event] = []

    if schema == "risk_alert.v1" and data.get("severity") in ("high", "critical"):
        events.append(
            Event(
                type=EventType.RISK_DETECTED,
                title=tr(
                    f"{data.get('severity', '').upper()} risk on {data.get('project_id')}",
                    f"{data.get('project_id')} {data.get('severity', '').upper()} 리스크 탐지",
                    f"{data.get('project_id')} 出现 {data.get('severity', '').upper()} 风险",
                    f"{data.get('project_id')}に{data.get('severity', '').upper()}リスク",
                ),
                summary=f"{data.get('signal', '')}\n→ {data.get('mitigation', '')}",
                severity="critical",
                url=_link("/"),
                task_ref=ref,
                data=edata,
            )
        )
    elif schema == "gate_review.v1" and data.get("decision") == "fail":
        conditions = "; ".join(data.get("conditions") or [])
        events.append(
            Event(
                type=EventType.GATE_FAILED,
                title=tr(
                    f"Gate {data.get('gate')} failed for {data.get('project_id')}",
                    f"{data.get('project_id')} 게이트 {data.get('gate')} 미통과",
                    f"{data.get('project_id')} 未通过阶段门 {data.get('gate')}",
                    f"{data.get('project_id')}がゲート{data.get('gate')}を通過せず",
                ),
                summary=conditions or tr("Critical criteria not met.", "필수 기준 미충족",
                                         "未满足关键标准。", "必須基準を満たしていません。"),
                severity="warning",
                url=_link("/"),
                task_ref=ref,
                data=edata,
            )
        )
    elif schema == "report.v1":
        # A5 stores the full report before it publishes this message: link to that report
        from ma_pmo.reports import store

        found = store.latest(data.get("scope") or None)
        report_id, title = (found[0], found[1].get("title")) if found else (None, None)
        events.append(
            Event(
                type=EventType.REPORT_GENERATED,
                title=tr(
                    f"{title or 'Report'} ready · {data.get('scope', '')}",
                    f"{title or '보고서'} 생성 · {data.get('scope', '')}",
                    f"{title or '报告'}已生成 · {data.get('scope', '')}",
                    f"{title or '報告書'}を作成しました · {data.get('scope', '')}",
                ),
                summary=str(data.get("executive_summary", ""))[:500],
                severity="info",
                url=_link(f"/reports?id={report_id}" if report_id else "/reports"),
                task_ref=ref,
                data={**edata, "report_id": report_id},
            )
        )

    if gated:
        events.append(
            Event(
                type=EventType.APPROVAL_REQUESTED,
                title=tr(
                    f"Approval needed: {schema} from {message.sender}",
                    f"승인 필요: {message.sender}의 {schema}",
                    f"需要审批：{message.sender} 提交的 {schema}",
                    f"承認が必要：{message.sender}からの{schema}",
                ),
                summary=tr(
                    f"confidence {message.confidence} · {message.task_ref}",
                    f"신뢰도 {message.confidence} · {message.task_ref}",
                    f"置信度 {message.confidence} · {message.task_ref}",
                    f"確信度 {message.confidence} · {message.task_ref}",
                ),
                severity="warning",
                url=_link("/approvals"),
                task_ref=ref,
                # roadmap 9: the Accountable decide, the Consulted are asked
                data={**edata, **_recipients(schema, data, ref, decide="A", consult="C"),
                      **({"exception": exception} if exception else {})},
            )
        )
    return events


def _recipients(schema: str | None, data: dict, task_ref: str, **roles_by_key: str) -> dict:
    """Who an event is for, from the roles of its decision; nothing when none are assigned."""
    from ma_pmo.core import decisions, roles

    kind, subject, _ = decisions.describe(schema, data, task_ref)
    project = decisions._project_of(kind, subject)
    found = {key: roles.who(kind, role, project) for key, role in roles_by_key.items()}
    return {"recipients": found} if any(found.values()) else {}


def approval_resolved_event(result: dict, recipients: dict | None = None) -> Event:
    approved = result.get("decision") == "approve"
    return Event(
        type=EventType.APPROVAL_RESOLVED,
        title=tr(
            f"Approval #{result.get('approval_id')} {'approved' if approved else 'rejected'}",
            f"승인 #{result.get('approval_id')} {'승인됨' if approved else '반려됨'}",
            f"审批 #{result.get('approval_id')} {'已批准' if approved else '已驳回'}",
            f"承認 #{result.get('approval_id')} {'承認済み' if approved else '却下'}",
        ),
        summary=tr(f"by {result.get('approver')}", f"처리자 {result.get('approver')}",
                   f"处理人 {result.get('approver')}", f"処理者 {result.get('approver')}"),
        severity="info",
        url=_link("/approvals"),
        data={**dict(result), **(recipients or {})},
    )


def make_test_event() -> Event:
    return Event(
        type=EventType.TEST,
        title=tr("MA-PMO test notification", "MA-PMO 테스트 알림",
                 "MA-PMO 测试通知", "MA-PMO テスト通知"),
        summary=tr(
            "If you can read this, the integration works. 🎉",
            "이 메시지가 보이면 연동이 정상입니다. 🎉",
            "如果您能看到这条消息，说明集成工作正常。🎉",
            "このメッセージが読めれば、連携は正常に動いています。🎉",
        ),
        url=_link("/"),
    )
