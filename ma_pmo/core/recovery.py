# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Retry and undo for a failed step (roadmap 15, step 3; docs/RECOVERY-EVAL.md).

A step that fails with a transient error (a timeout, a connection or other operating-system
error, `runs.Transient`) runs again, up to `MA_PMO_STEP_RETRIES` more times. Any other error is
permanent and not retried. Every failed attempt is undone first, through the journal its writers
kept (`runs.note`):

- messages stay in the append-only log, marked undone (their dedupe key gets the `undone:`
  prefix): they leave the board, the run's output and report, and a retry can write the same
  position again. Their pending approvals are withdrawn.
- KPI events, risks and reports are deleted.
- allocations A3 replaced are put back as they were.

Each failed attempt leaves a `recovery` decision record with what was undone and what followed.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import delete, select, update

from ma_pmo.core import decisions, runs
from ma_pmo.db.models import AgentMessageRow, Allocation, Approval, KpiEvent, Report, Risk
from ma_pmo.db.session import get_session

RETRIED, FAILED = "retried", "run failed"
WITHDRAWN = "withdrawn"  # decision of an approval whose message was undone


def is_transient(error: BaseException) -> bool:
    return isinstance(error, (runs.Transient, TimeoutError, ConnectionError, OSError))


def undo(journal: list[dict[str, Any]], attempt: int) -> list[dict[str, Any]]:
    """Undo what one attempt wrote; returns what was undone, latest first."""
    undone: list[dict[str, Any]] = []
    with get_session() as s:
        for entry in reversed(journal):
            kind = entry["kind"]
            if kind == "message":
                row = s.get(AgentMessageRow, entry["id"])
                if row is None:
                    continue
                if row.dedupe_key and not row.dedupe_key.startswith(runs.UNDONE):
                    row.dedupe_key = f"{runs.UNDONE}{attempt}:{row.dedupe_key}"
                withdrawn = s.execute(update(Approval).where(
                    Approval.message_id == row.message_id, Approval.decision == "pending")
                    .values(decision=WITHDRAWN)).rowcount  # type: ignore[attr-defined]
                undone.append({"kind": kind, "id": row.message_id,
                               "schema": (row.payload or {}).get("schema"),
                               "approvals_withdrawn": withdrawn})
            elif kind in ("kpi", "risk", "report"):
                table: Any = {"kpi": KpiEvent, "risk": Risk, "report": Report}[kind]
                gone = s.execute(delete(table).where(table.id == entry["id"])).rowcount  # type: ignore[attr-defined]
                if gone:
                    undone.append({"kind": kind, "id": entry["id"]})
            elif kind == "allocations":
                projects = entry["projects"]
                s.execute(delete(Allocation).where(Allocation.project_id.in_(projects)))
                for a in entry["before"]:
                    s.add(Allocation(**a))
                undone.append({"kind": kind, "projects": projects,
                               "restored": len(entry["before"])})
    return undone


def record(run_id: str, workflow: str, step_id: str, agent: str, seq: int, attempt: int,
           error: BaseException, transient: bool, undone: list[dict[str, Any]],
           followed: str) -> dict[str, Any]:
    what = f"{type(error).__name__}: {str(error)[:300]}"
    return decisions.record(
        "recovery", f"{run_id}/{step_id}/attempt {attempt}",
        f"{agent} step {seq} failed on attempt {attempt}: {followed}", "committed",
        context=what, run_id=run_id,
        outcome={"chosen": followed, "transient": transient, "attempt": attempt},
        consequences=[{"undone": u} for u in undone] or [{"undone": None,
                                                           "note": "nothing was written"}],
        decision_makers=[{"who": "executor", "role": "recovery rules"}])


def recovered(run_id: str) -> list[dict[str, Any]]:
    """The recovery records of a run, oldest first."""
    from ma_pmo.db.models import DecisionRecord

    with get_session() as s:
        rows = s.scalars(select(DecisionRecord).where(
            DecisionRecord.run_id == run_id, DecisionRecord.kind == "recovery")
            .order_by(DecisionRecord.created_at)).all()
        return [decisions.as_dict(r) for r in rows]
