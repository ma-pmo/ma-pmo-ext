# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""SQLAlchemy data models — paper §6.

Lightweight first (SQLite); the same models work unchanged on Postgres in production.

Every row belongs to a workspace (`Scoped`). Names people choose (portfolio, project, task,
resource and knowledge ids) are unique within a workspace, so those tables have a composite key
and composite foreign keys: a row cannot point at another workspace's project. Generated ids
(runs, messages, risks, reports) stay globally unique.
"""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from ma_pmo.core import workspace
from ma_pmo.core.workspace import DEFAULT_WORKSPACE

__all__ = ["DEFAULT_WORKSPACE"]  # re-exported for callers that only know the models


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Workspace(Base):
    __tablename__ = "workspace"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Membership(Base):
    """A role a principal (a key name, or a custom authenticator's subject) has in a workspace.

    Not `Scoped`: a request reads the caller's memberships before it knows its workspace."""

    __tablename__ = "membership"
    __table_args__ = (UniqueConstraint("workspace_id", "principal", "role", name="uq_membership"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspace.id"))
    principal: Mapped[str] = mapped_column(String, index=True)
    role: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Scoped:
    """A row that belongs to one workspace."""

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspace.id"), index=True)


@event.listens_for(Scoped, "init", propagate=True)
def _in_current_workspace(target: Scoped, args: tuple, kwargs: dict) -> None:
    # set on construction, so `merge` looks up the right composite key
    kwargs.setdefault("workspace_id", workspace.current())


def _key() -> PrimaryKeyConstraint:
    return PrimaryKeyConstraint("workspace_id", "id")


def _ref(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(["workspace_id", column], [f"{table}.workspace_id", f"{table}.id"])


class Portfolio(Scoped, Base):
    __tablename__ = "portfolio"
    __table_args__ = (_key(),)
    id: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    period: Mapped[str] = mapped_column(String)  # e.g. 2026-Q1
    plan_start: Mapped[str | None] = mapped_column(String, nullable=True)  # ISO week, e.g. 2026-W03

    projects: Mapped[list[Project]] = relationship(back_populates="portfolio")


class Project(Scoped, Base):
    __tablename__ = "project"
    __table_args__ = (_key(), _ref("portfolio_id", "portfolio"))
    id: Mapped[str] = mapped_column(String)
    portfolio_id: Mapped[str] = mapped_column(String)
    skill: Mapped[str] = mapped_column(String, default="")
    planned_start: Mapped[str | None] = mapped_column(String, nullable=True)
    planned_finish: Mapped[str | None] = mapped_column(String, nullable=True)
    deadline: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="green")  # green|amber|red

    portfolio: Mapped[Portfolio] = relationship(back_populates="projects")
    tasks: Mapped[list[Task]] = relationship(back_populates="project")


class Task(Scoped, Base):
    __tablename__ = "task"
    __table_args__ = (_key(), _ref("project_id", "project"))
    id: Mapped[str] = mapped_column(String)
    project_id: Mapped[str] = mapped_column(String)
    wbs: Mapped[str] = mapped_column(String, default="")
    effort: Mapped[float] = mapped_column(Float, default=0.0)
    deps: Mapped[list] = mapped_column(JSON, default=list)  # task_id[]
    percent_complete: Mapped[float] = mapped_column(Float, default=0.0)
    # hours logged on the task, None when the tracker records none (agents/evm.py, cost)
    actual_hours: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)

    project: Mapped[Project] = relationship(back_populates="tasks")


class Resource(Scoped, Base):
    __tablename__ = "resource"
    __table_args__ = (_key(),)
    id: Mapped[str] = mapped_column(String)
    skill: Mapped[str] = mapped_column(String, default="")
    capacity: Mapped[float] = mapped_column(Float, default=40.0)  # hours per week


class Allocation(Scoped, Base):
    __tablename__ = "allocation"
    __table_args__ = (_ref("project_id", "project"), _ref("resource_id", "resource"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(String)
    resource_id: Mapped[str] = mapped_column(String)
    week: Mapped[str] = mapped_column(String)
    hours: Mapped[float] = mapped_column(Float, default=0.0)


class Risk(Scoped, Base):
    __tablename__ = "risk"
    __table_args__ = (_ref("project_id", "project"),)
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String)
    signal: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String, default="medium")
    detected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    materialized_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    mitigation: Mapped[str] = mapped_column(Text, default="")
    # A4's chance that the tasks behind it slip, its interval and reasons (roadmap 13, step 2)
    assessment: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class Report(Scoped, Base):
    __tablename__ = "report"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    scope: Mapped[str] = mapped_column(String)
    generated_by: Mapped[str] = mapped_column(String, default="A5")
    content: Mapped[dict] = mapped_column(JSON)  # report.v2 (report.v1 in rows from 0.7.x)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Run(Scoped, Base):
    """One execution of a scenario or an orchestrated goal (see core/runs.py)."""

    __tablename__ = "run"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    kind: Mapped[str] = mapped_column(String)  # scenario | orchestrate
    workflow: Mapped[str] = mapped_column(String)  # scenario id, or the goal
    scope: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="running", index=True)
    thread_id: Mapped[str | None] = mapped_column(String, nullable=True)  # LangGraph thread
    trace_id: Mapped[str | None] = mapped_column(String, nullable=True)  # OpenTelemetry
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # what a resume needs
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # final trace
    lease_owner: Mapped[str | None] = mapped_column(String, nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LlmCall(Scoped, Base):
    """One LLM call and what it cost (see core/costs.py). Retries are real spend, so each counts."""

    __tablename__ = "llm_call"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    step_seq: Mapped[int | None] = mapped_column(Integer, nullable=True)
    agent: Mapped[str] = mapped_column(String)
    model: Mapped[str] = mapped_column(String, index=True)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)  # includes cached ones
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cache_read_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cache_write_tokens: Mapped[int] = mapped_column(Integer, default=0)
    usd: Mapped[float | None] = mapped_column(Float, nullable=True)  # null: price unknown
    price_version: Mapped[str | None] = mapped_column(String, nullable=True)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, index=True)
    # set for spend outside real runs, kept after its throwaway workspace is gone: dry_run, replay
    purpose: Mapped[str | None] = mapped_column(String, nullable=True)


class Recommendation(Scoped, Base):
    """A suggestion to move one workflow step to the fast model, with the replay that backs it.

    Nothing changes until a person approves; approving makes a draft (see core/replay.py).
    """

    __tablename__ = "recommendation"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_id: Mapped[str] = mapped_column(String, index=True)
    step_id: Mapped[str] = mapped_column(String)
    base_version: Mapped[int] = mapped_column(Integer)
    verdict: Mapped[str] = mapped_column(String)  # recommended | not_recommended | inconclusive
    report: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String, default="proposed")  # proposed|approved|rejected
    created_by: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    decided_by: Mapped[str | None] = mapped_column(String, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    draft_version: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Budget(Scoped, Base):
    """A spending limit in USD for this workspace: per calendar month, or per run.

    Past `warn_usd` people are told; past `limit_usd` agents use their deterministic fallbacks
    (see core/budgets.py).
    """

    __tablename__ = "budget"
    __table_args__ = (UniqueConstraint("workspace_id", "kind", name="uq_budget"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String)  # month | run
    warn_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    limit_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    warned_for: Mapped[str | None] = mapped_column(String, nullable=True)  # month already warned
    updated_by: Mapped[str] = mapped_column(String, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class WorkflowVersion(Scoped, Base):
    """One saved version of a workflow in a workspace (see core/workflow_store.py).

    The spec never changes once saved; a draft becomes the workflow in use when it is published.
    """

    __tablename__ = "workflow_version"
    __table_args__ = (UniqueConstraint("workspace_id", "workflow_id", "version",
                                       name="uq_workflow_version"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_id: Mapped[str] = mapped_column(String, index=True)
    version: Mapped[int] = mapped_column(Integer)
    spec: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String, default="draft")  # draft | published
    note: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    published_by: Mapped[str | None] = mapped_column(String, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class RunStep(Scoped, Base):
    """One agent's work inside a run."""

    __tablename__ = "run_step"
    __table_args__ = (UniqueConstraint("run_id", "seq", name="uq_run_step_run_id_seq"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("run.id"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    agent: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="running")
    attempts: Mapped[int] = mapped_column(Integer, default=1)
    output_schemas: Mapped[list] = mapped_column(JSON, default=list)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # reused on resume
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AgentMessageRow(Scoped, Base):
    """Immutable (append-only) log of §4 messages, for audit and reproducibility."""

    __tablename__ = "agent_message"
    message_id: Mapped[str] = mapped_column(String, primary_key=True)
    sender: Mapped[str] = mapped_column(String)
    receiver: Mapped[str] = mapped_column(String)
    intent: Mapped[str] = mapped_column(String)
    task_ref: Mapped[str] = mapped_column(String)
    payload: Mapped[dict] = mapped_column(JSON)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    human_gate_required: Mapped[bool] = mapped_column(Boolean, default=False)
    # EvidenceRef dicts the message rests on; None for messages written before 0.7
    evidence: Mapped[list | None] = mapped_column(JSON, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    run_id: Mapped[str | None] = mapped_column(
        ForeignKey("run.id", name="fk_agent_message_run_id"), nullable=True, index=True
    )
    # set inside a run step: a retried step cannot write the same row twice
    dedupe_key: Mapped[str | None] = mapped_column(String, nullable=True, unique=True, index=True)
    # conversation envelope (0.10): None for messages written before it
    conversation_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    in_reply_to: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    reply_by: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Approval(Scoped, Base):
    __tablename__ = "approval"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_id: Mapped[str] = mapped_column(ForeignKey("agent_message.message_id"))
    approver: Mapped[str | None] = mapped_column(String, nullable=True)
    # pending | approve | reject | cancelled (its run ended first) | superseded (a later request
    # that asked the same question was decided)
    decision: Mapped[str] = mapped_column(String, default="pending")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    run_id: Mapped[str | None] = mapped_column(
        ForeignKey("run.id", name="fk_approval_run_id"), nullable=True, index=True
    )
    # why a person is asked beyond the message's own gate, e.g. a commit gate holding a decision
    # its reviews challenged: {"kind": "review_pending", "challenges": [...], "missing": [...]}
    reason: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # first approvals of a decision two people must approve: [{who, at, rationale}]
    signoffs: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # the person's reason; required to reject and to approve a decision review challenged
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)


class KnowledgeDoc(Scoped, Base):
    """Knowledge / lessons-learned corpus (A7 RAG). Lightweight: for local lexical search.

    `title`/`text` are English; `translations` holds other languages, e.g.
    {"ko": {"title": ..., "text": ...}}. In production, add a pgvector/Qdrant embedding
    column (see connectors/vectordb.py).
    """

    __tablename__ = "knowledge_doc"
    __table_args__ = (_key(),)
    id: Mapped[str] = mapped_column(String)
    project_ref: Mapped[str] = mapped_column(String, default="")  # past project
    title: Mapped[str] = mapped_column(String)
    text: Mapped[str] = mapped_column(Text)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    translations: Mapped[dict] = mapped_column(JSON, default=dict)


class KpiEvent(Scoped, Base):
    """Five-axis telemetry (§7). axis ∈ {time,resource,delivery,risk,cost}."""

    __tablename__ = "kpi_event"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    axis: Mapped[str] = mapped_column(String)
    metric: Mapped[str] = mapped_column(String)
    value: Mapped[float] = mapped_column(Float)
    project_id: Mapped[str | None] = mapped_column(String, nullable=True)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    ts: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    run_id: Mapped[str | None] = mapped_column(
        ForeignKey("run.id", name="fk_kpi_event_run_id"), nullable=True, index=True
    )
    # set inside a run step: a retried step cannot write the same row twice
    dedupe_key: Mapped[str | None] = mapped_column(String, nullable=True, unique=True, index=True)


class DecisionRecord(Scoped, Base):
    """One decision in MADR form: what was decided, by whom, on what, whom they consulted and
    told, and what follows (core/decisions.py). Gate and report decisions, approvals, workflow
    publishes, model recommendations and budget changes each leave one."""

    __tablename__ = "decision_record"
    id: Mapped[str] = mapped_column(String, primary_key=True)  # DEC-<hex>
    # gate | risk | allocation | report | schedule | workflow_publish | model_recommendation |
    # budget | recovery | other
    kind: Mapped[str] = mapped_column(String, index=True)
    subject: Mapped[str] = mapped_column(String, index=True)  # e.g. PROJ-31/G3-execution
    title: Mapped[str] = mapped_column(String)
    # proposed -> committed | accepted | rejected; superseded when a newer one replaces it
    status: Mapped[str] = mapped_column(String)
    context: Mapped[str | None] = mapped_column(Text, nullable=True)
    drivers: Mapped[list | None] = mapped_column(JSON, nullable=True)  # evidence refs
    options: Mapped[list | None] = mapped_column(JSON, nullable=True)  # the decision, alternatives
    outcome: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # chosen, justification
    decision_makers: Mapped[list | None] = mapped_column(JSON, nullable=True)  # {who, role}
    consulted: Mapped[list | None] = mapped_column(JSON, nullable=True)  # reviewers, verdicts
    informed: Mapped[list | None] = mapped_column(JSON, nullable=True)  # who was told
    consequences: Mapped[list | None] = mapped_column(JSON, nullable=True)  # conditions, follow-ups
    supersedes: Mapped[str | None] = mapped_column(String, nullable=True)
    run_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    message_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    approval_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Communication(Scoped, Base):
    """One notification attempt: which event went to which channel, and whether it got there
    (sent, failed, or skipped with the reason: a dry run, no notifier, not subscribed, a paused
    notifier). Written by integrations/dispatch.py; the decision log's `informed` reads it."""

    __tablename__ = "communication"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event: Mapped[str] = mapped_column(String, index=True)  # e.g. approval.requested
    channel: Mapped[str] = mapped_column(String)  # notifier name; "-" when none was tried
    target: Mapped[str] = mapped_column(String, default="")  # the task_ref it is about
    title: Mapped[str] = mapped_column(String, default="")
    severity: Mapped[str] = mapped_column(String, default="info")
    status: Mapped[str] = mapped_column(String, index=True)  # sent | failed | skipped
    error: Mapped[str | None] = mapped_column(String, nullable=True)  # or the skip reason
    message_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    decision_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    approval_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    run_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Commitment(Scoped, Base):
    """C(debtor, creditor, antecedent, consequent): who owes what to whom, by when (Singh).

    conditional (antecedent not yet true) -> active -> satisfied, or violated (due passed, or
    cancelled while active), expired (antecedent not true by detach_by), cancelled (while
    conditional) or released (by the creditor). Every operation is also a commitment.v1 message
    in the source's conversation (core/commitments.py).
    """

    __tablename__ = "commitment"
    id: Mapped[str] = mapped_column(String, primary_key=True)  # COM-<hex>
    # gate_condition | approval_condition | alternative | question
    kind: Mapped[str] = mapped_column(String)
    debtor: Mapped[str] = mapped_column(String, index=True)  # agent, person or project team
    creditor: Mapped[str] = mapped_column(String)
    antecedent: Mapped[str | None] = mapped_column(Text, nullable=True)
    consequent: Mapped[str] = mapped_column(Text)
    detach_by: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    due: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    state: Mapped[str] = mapped_column(String, index=True)
    project_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    source_message: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    source_decision: Mapped[str | None] = mapped_column(String, nullable=True)
    source_approval: Mapped[int | None] = mapped_column(Integer, nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(String, nullable=True)
    # how a tracker can tell it is done, e.g. {"kind": "gate_criterion", "gate": ..., "index": 1}
    check: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    evidence: Mapped[list | None] = mapped_column(JSON, nullable=True)  # what discharged it
    history: Mapped[list | None] = mapped_column(JSON, nullable=True)  # {op, by, at, note}
    violated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # escalation steps taken since the violation: 1 debtor told, 2 accountable told, 3 reopened
    escalation: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class RoleAssignment(Scoped, Base):
    """Who is Responsible, Accountable, Consulted and Informed for a kind of decision, in one
    project or (project "") all of them (core/roles.py)."""

    __tablename__ = "role_assignment"
    __table_args__ = (UniqueConstraint("workspace_id", "kind", "project_id", "role", "person",
                                       name="uq_role_assignment"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String)  # gate, budget, question, ..., or * for every kind
    project_id: Mapped[str] = mapped_column(String, default="")  # "" = every project
    role: Mapped[str] = mapped_column(String)  # R | A | C | I
    person: Mapped[str] = mapped_column(String)
    created_by: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class RaidItem(Scoped, Base):
    """A risk, assumption, issue or dependency a person tracks (core/raid.py, UI/UX phase 3).

    `key` names where it came from: `manual:<id>` for one a person wrote, or the signal it was
    taken from (`risk:<project>`, `blocked:<task>`, `commitment:<id>`, `tolerance:<project>`),
    so an item found by the agents is stored only once someone acts on it."""

    __tablename__ = "raid_item"
    __table_args__ = (UniqueConstraint("workspace_id", "key", name="uq_raid_item_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String)
    kind: Mapped[str] = mapped_column(String)  # risk | assumption | issue | dependency
    project_id: Mapped[str] = mapped_column(String, default="")
    title: Mapped[str] = mapped_column(String)
    detail: Mapped[str] = mapped_column(Text, default="")
    owner: Mapped[str] = mapped_column(String, default="")
    status: Mapped[str] = mapped_column(String, default="open")  # open | closed
    resolution: Mapped[str] = mapped_column(Text, default="")
    actions: Mapped[list] = mapped_column(JSON, default=list)  # commitment ids
    created_by: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Policy(Scoped, Base):
    """One version of a workspace's policy: each guardrail's mode and parameters (roadmap 10).
    The highest version is in force; with none, the built-in defaults apply (version 0)."""

    __tablename__ = "policy"
    __table_args__ = (UniqueConstraint("workspace_id", "version", name="uq_policy_version"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[int] = mapped_column(Integer)
    document: Mapped[dict] = mapped_column(JSON)  # {"guardrails": {name: {mode, params}}}
    note: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(String, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class GuardrailCheck(Scoped, Base):
    """One guardrail result (guardrail.v1): what was checked where, under which policy version,
    what the check found (`outcome`) and what took effect (`decision`; allow in observe mode)."""

    __tablename__ = "guardrail_check"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, index=True)
    point: Mapped[str] = mapped_column(String, index=True)  # input|retrieval|execution|output|...
    mode: Mapped[str] = mapped_column(String)  # observe | enforce
    decision: Mapped[str] = mapped_column(String, index=True)  # allow|modify|ask|block
    outcome: Mapped[str] = mapped_column(String)
    reason: Mapped[str] = mapped_column(Text, default="")
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    policy_version: Mapped[int] = mapped_column(Integer, default=0)
    run_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    message_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
