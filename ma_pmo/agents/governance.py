# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""A6 Governance agent — methodology/quality gates (§3.2). [operational]

Flow: collect mock status -> deterministic gate review (fact check, no LLM) -> gate_review.v1
      -> gate KPI (delivery axis) -> conditional/fail sets human_gate_required (approval).

When the workflow lets this step read earlier posts (`reads`), A6 also reviews each decision as
its builder: it checks the project against A4's risks and A3's allocation (agents/cross_checks.py)
and posts one review.v1 verdict per constraint, with the evidence. The decision itself does not
change here; a commit gate decides what a challenged decision needs.
"""
from __future__ import annotations

from ma_pmo.agents import common, cross_checks, lessons
from ma_pmo.agents.base import BaseAgent
from ma_pmo.agents.gates import evaluate_gate, normalize_gate
from ma_pmo.connectors.base import IssueTrackerConnector
from ma_pmo.core import kpi, protocol
from ma_pmo.core.i18n import tr
from ma_pmo.core.kpi import Axis
from ma_pmo.core.schemas.message import AgentMessage, EvidenceRef, Intent, MessagePayload
from ma_pmo.core.schemas.payloads.gate_review_v1 import ChecklistItem, GateReviewV1
from ma_pmo.core.scope import DEFAULT_SCOPE
from ma_pmo.core.state.blackboard import PortfolioState
from ma_pmo.integrations.registry import get_tracker

_ROLE = """You are the PMO governance agent. Review deliverables against gate criteria
and checklists."""

def _read(project: dict, criteria: list) -> list[EvidenceRef]:
    """The tracker fields the gate's criteria read, each once, where the project has them."""
    fields: list[str] = []
    for c in criteria:
        fields += [f for f in c.fields if f in project and f not in fields]
    return [EvidenceRef(kind="tracker", ref=project["project_id"], field=f) for f in fields]


# decision -> delivery-axis KPI value (pass=1, conditional=0.5, fail=0)
_SCORE = {"pass": 1.0, "conditional": 0.5, "fail": 0.0}


class GovernanceAgent(BaseAgent[GateReviewV1]):
    agent_id = "A6"
    function = "Governance (gates/quality)"
    role_prompt = _ROLE
    output_schema = GateReviewV1

    def __init__(self, tracker: IssueTrackerConnector | None = None) -> None:
        self.tracker = tracker or get_tracker()

    def run(self, state: PortfolioState) -> dict:
        scope = state.get("task_ref", DEFAULT_SCOPE)
        gate = normalize_gate(state.get("gate", "G2-planning"))
        status = self.tracker.get_portfolio_status(scope)
        outputs, messages = [], []
        found = lessons.on_board(state)  # empty unless the workflow lets it read
        for proj in status.get("projects", []):
            review, msg = self._review(proj, gate, scope, found)
            outputs.append(common.entry(self.agent_id, "gate_review.v1", review))
            messages.append(common.wire(msg))
            if "board" in state:  # builder review, only where the workflow grants reading
                for verdict in cross_checks.gate_checks(proj, state["board"],
                                                        state.get("board_steps", []),
                                                        review.decision):
                    outputs.append(cross_checks.publish_review(
                        self.agent_id, verdict, msg.message_id, msg.task_ref))
        return {"outputs": outputs, "messages": messages}

    def review_project(
        self, project_id: str, gate: str = "G2-planning", scope: str = DEFAULT_SCOPE
    ) -> dict | None:
        proj = common.find_project(self.tracker, scope, project_id)
        if proj is None:
            return None
        review, _ = self._review(proj, gate, scope)
        return review.model_dump()

    def _review(self, proj: dict, gate: str, scope: str,
                found: list[dict] | None = None) -> tuple[GateReviewV1, AgentMessage]:
        decision, criteria, conditions = evaluate_gate(proj, gate)
        checklist = [ChecklistItem(criterion=c.name, passed=c.passed, note=c.note)
                     for c in criteria]
        cited = lessons.lesson_ids(found or [])
        if cited:  # recorded with the decision, which the lessons do not change
            checklist.append(ChecklistItem(
                criterion="lessons_reviewed", passed=True,
                note=tr(f"lessons learned considered: {', '.join(cited)}",
                        f"검토한 과거 교훈: {', '.join(cited)}",
                        f"已参考的经验教训：{', '.join(cited)}",
                        f"参照した教訓：{', '.join(cited)}")))
        review = GateReviewV1(
            project_id=proj["project_id"],
            gate=gate,
            decision=decision,
            checklist=checklist,
            conditions=conditions,
        )

        kpi.record(
            Axis.DELIVERY,
            "gate_review",
            _SCORE[decision],
            project_id=proj["project_id"],
            meta={"gate": gate, "decision": decision},
        )

        gate_required = decision in {"conditional", "fail"}  # anything but pass needs human review
        msg = AgentMessage(
            sender=self.agent_id,
            receiver="A1",
            intent=Intent.PROPOSE if gate_required else Intent.INFORM,
            task_ref=f"{scope}/{proj['project_id']}",
            payload=MessagePayload(schema_="gate_review.v1", data=review.model_dump()),
            confidence=0.95,  # deterministic
            human_gate_required=gate_required,
            # the tracker fields the criteria read, then the lessons considered
            evidence=_read(proj, criteria) + lessons.evidence(found or []),
        )
        return review, protocol.publish(msg)
