# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Input and output fingerprints of a run (roadmap 15, step 2; docs/CONSISTENCY-EVAL.md).

The input fingerprint is taken when a scenario run starts: the workflow spec, the policy version,
the lessons, the portfolio status the tracker returns for the scope, and the workspace history
agents read (stored reports for the scope, pending approvals). The output fingerprint is taken
when it finishes: its messages and the commit gate's outcome, with values that only name
something (ids, times) replaced, so two runs that did the same thing get the same digest.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from sqlalchemy import func, select

from ma_pmo.db.models import AgentMessageRow, Approval, KnowledgeDoc, LlmCall, Report
from ma_pmo.db.session import get_session

FORMAT = "ma-pmo-fingerprint/1"
_ID = re.compile(r"^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
                 r"|(?:RPT|DEC|COM|run)-[0-9A-Za-z]+)$")
_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")


def digest(value: Any) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


# ---- input ------------------------------------------------------------------------------------

def input_parts(spec: dict[str, Any], scope: str) -> dict[str, str]:
    """Each part of the input, digested; the fingerprint is the digest of these."""
    from ma_pmo.core import policy
    from ma_pmo.integrations.registry import get_tracker

    with get_session() as s:
        lessons = sorted((d.id, d.text) for d in s.scalars(select(KnowledgeDoc)))
        reports = sorted(s.scalars(select(Report.id).where(Report.scope == scope)))
        pending = sorted(s.scalars(select(Approval.message_id).where(
            Approval.decision == "pending")))
    try:
        status: Any = get_tracker().get_portfolio_status(scope)
    except Exception as e:  # noqa: BLE001  (a tracker that cannot answer is part of the input)
        status = {"unavailable": type(e).__name__}
    return {"spec": digest(spec), "policy": digest(policy.version()),
            "lessons": digest(lessons), "tracker": digest(status),
            "history": digest({"reports": reports, "pending_approvals": pending})}


def take_input(spec: dict[str, Any], scope: str) -> dict[str, Any]:
    parts = input_parts(spec, scope)
    return {"format": FORMAT, "digest": digest(parts), "parts": parts}


# ---- output -----------------------------------------------------------------------------------

def _named(value: Any, own: dict[str, str]) -> Any:
    """Replace values that only name something: own message ids by their digest, other ids by
    <id>, date-times by <time>."""
    if isinstance(value, dict):
        return {k: _named(v, own) for k, v in value.items()}
    if isinstance(value, list):
        return [_named(v, own) for v in value]
    if isinstance(value, str):
        if value in own:
            return own[value]
        if _ID.match(value):
            return "<id>"
        if _TIME.match(value):
            return "<time>"
    return value


def _message(m: AgentMessageRow) -> dict[str, Any]:
    return {"sender": m.sender, "receiver": m.receiver, "intent": m.intent,
            "schema": (m.payload or {}).get("schema") if isinstance(m.payload, dict) else None,
            "task_ref": m.task_ref, "confidence": m.confidence,
            "human_gate_required": m.human_gate_required, "payload": m.payload,
            "evidence": m.evidence or []}


def take_output(run_id: str) -> dict[str, Any]:
    from ma_pmo.core import runs

    with get_session() as s:
        rows = [(m.message_id, _message(m)) for m in s.scalars(
            select(AgentMessageRow).where(AgentMessageRow.run_id == run_id,
                                          runs.live(AgentMessageRow.dedupe_key)))]
    ids = {mid for mid, _ in rows}
    blank = dict.fromkeys(ids, "<ref>")
    first = {mid: "m:" + digest(_named(msg, blank))[:16] for mid, msg in rows}
    messages = sorted((_named(msg, first) for _, msg in rows), key=digest)
    commit = sorted(({"message": first.get(o["message_id"], "<id>"), "status": o["status"],
                      "challenges": sorted(first.get(c, "<id>") for c in o["challenges"]),
                      "alternatives": sorted(first.get(c, "<id>")
                                             for c in o.get("alternatives", [])),
                      "missing": sorted(o["missing"])}
                     for o in runs.get_state(run_id).get("commit") or []), key=digest)
    return {"format": FORMAT, "digest": digest({"messages": messages, "commit": commit}),
            "messages": len(messages), "llm_calls": llm_calls(run_id)}


def llm_calls(run_id: str) -> int:
    with get_session() as s:
        return s.scalar(select(func.count()).select_from(LlmCall).where(
            LlmCall.run_id == run_id)) or 0


# ---- comparing ------------------------------------------------------------------------------

def earlier(run_id: str) -> dict[str, Any]:
    """The consistency part of the verification report: earlier runs of the same workflow in
    this workspace with the same input fingerprint, and whether their output was the same."""
    from ma_pmo.core import runs
    from ma_pmo.db.models import Run

    state = runs.get_state(run_id)
    mine_in, mine_out = state.get("input"), state.get("output")
    if not mine_in or not mine_out:
        return {"fingerprinted": False, "earlier": [], "attention": []}
    with get_session() as s:
        me = s.get(Run, run_id)
        assert me is not None
        rows = s.scalars(select(Run).where(Run.workflow == me.workflow, Run.id != run_id,
                                           Run.started_at <= me.started_at)
                         .order_by(Run.started_at.desc())).all()
        same = [(r.id, (r.state or {}).get("output")) for r in rows
                if ((r.state or {}).get("input") or {}).get("digest") == mine_in["digest"]]
    out, attention = [], []
    for rid, theirs in same:
        if not theirs:
            continue
        deterministic = not mine_out["llm_calls"] and not theirs.get("llm_calls")
        equal = theirs["digest"] == mine_out["digest"]
        out.append({"run_id": rid, "same_output": equal, "deterministic": deterministic})
        if deterministic and not equal:
            attention.append(f"same input as run {rid} but a different output, with no LLM call")
    return {"fingerprinted": True, "input": mine_in["digest"], "output": mine_out["digest"],
            "llm_calls": mine_out["llm_calls"], "earlier": out, "attention": attention}
