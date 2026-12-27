# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The one executor: runs a WorkflowSpec as a LangGraph graph.

Every run goes through here, whether it came from a scenario or from a goal routed by A1. A step
starts when the steps it `needs` are done, so independent steps run in parallel and a step with
several prerequisites waits for all of them.

`run_step` rows are the source of truth, not graph state. That is what makes a run resumable: a
step already finished is skipped, and its saved outputs are read back in workflow order. With
`pause_on_gate`, once a step has queued an approval the steps after it do nothing, and the run
is left `waiting_approval`; steps already running in parallel finish first.

A step that needs a fact from a person raises `questions.NeedsInput`: its questions are posted,
it and the steps that need it wait, the others go on, and the run is left `input_required`. An
answer (or a question's default, when nobody answered in time) resumes the run, and the step
runs again with the answers in its state (`answers`, and `unconfirmed` for defaults).

A step reads only what its `reads` mode allows (core/board.py): an isolated step gets no `board`
in its state at all, the others get the posts of steps that finished before it could start.
"""
from __future__ import annotations

import operator
import time
from dataclasses import dataclass
from typing import Annotated, Any, TypedDict, cast

from langgraph.graph import END, START, StateGraph

from ma_pmo.agents import registry
from ma_pmo.agents.orchestrator_rules import _headline
from ma_pmo.agents.registry import WORKERS
from ma_pmo.core import board, llm, questions, recovery, runs, safety, tracing
from ma_pmo.core.config import get_settings
from ma_pmo.core.i18n import tr
from ma_pmo.core.obs import get_logger
from ma_pmo.core.state.blackboard import PortfolioState
from ma_pmo.core.state.checkpointer import shared_checkpointer
from ma_pmo.core.workflow import WorkflowSpec, WorkflowStep

_log = get_logger("executor")


class _GraphState(TypedDict, total=False):
    visited: Annotated[list[str], operator.add]


@dataclass
class Outcome:
    outputs: list[dict]  # in workflow order
    phases: list[dict]  # one execute phase per finished step, in workflow order
    paused: bool
    waiting_input: bool = False  # a step asked a person and waits for the answer
    questions: list[dict] | None = None


def _phase(agent_id: str, elapsed_ms: float, outputs: list[dict]) -> dict:
    name = registry.title(agent_id)
    return {
        "phase": "execute",
        "agent": agent_id,
        "function": name,
        "title": tr(f"Execute — {agent_id} {name}", f"수행 — {agent_id} {name}",
                    f"执行：{agent_id} {name}", f"実行：{agent_id} {name}"),
        "elapsed_ms": elapsed_ms,
        "results": [
            {"schema": o.get("schema"), "headline": _headline(o.get("schema"), o.get("data") or {})}
            for o in outputs
        ],
    }


def _run_step(spec: WorkflowSpec, step: WorkflowStep, seq: int, run_id: str, scope: str,
              goal: str) -> bool:
    """Run one step, retrying a transient failure; every failed attempt is undone first
    (core/recovery.py). False when it stopped to ask a person (it runs again once answered)."""
    settings = get_settings()
    attempt = 0
    while True:
        attempt += 1
        journal: list[dict] = []
        try:
            return _attempt(spec, step, seq, run_id, scope, goal, journal)
        except Exception as e:
            transient = recovery.is_transient(e)
            again = transient and attempt <= settings.step_retries
            undone = recovery.undo(journal, attempt)
            recovery.record(run_id, spec.id, step.id, step.agent, seq, attempt, e, transient,
                            undone, recovery.RETRIED if again else recovery.FAILED)
            _log.warning("execute_failed", agent=step.agent, attempt=attempt,
                         error=type(e).__name__, transient=transient, retry=again,
                         undone=len(undone))
            if not again:
                raise
            time.sleep(settings.step_retry_wait_s * 2 ** (attempt - 1))


def _attempt(spec: WorkflowSpec, step: WorkflowStep, seq: int, run_id: str, scope: str,
             goal: str, journal: list[dict]) -> bool:
    agent_id, workflow = step.agent, spec.id
    saved = runs.get_state(run_id)
    state = cast(PortfolioState, {"task_ref": scope, "goal": goal, **step.params,
                                  "answers": saved.get("answers") or {},
                                  "unconfirmed": saved.get("unconfirmed") or []})
    posts = board.view(run_id, spec, step.id)
    if posts is not None:  # isolated steps get no board at all
        state["board"] = posts
        state["board_steps"] = board.sources(spec, step.id)
    _log.info("execute_start", agent=agent_id, function=registry.title(agent_id))
    started = time.perf_counter()
    with tracing.span(f"invoke_agent {agent_id}", {
        tracing.OPERATION: "invoke_agent", tracing.AGENT_ID: agent_id,
        tracing.AGENT_NAME: registry.title(agent_id), tracing.SCENARIO: workflow,
    }), runs.step(agent_id, seq) as handle, llm.use_tier(step.model_tier):
        handle.journal = journal  # the caller undoes it if this attempt fails
        if safety.stopped(agent=agent_id):  # switched off (roadmap 10): the step does nothing
            handle.result = {"outputs": [], "phase": {**_phase(agent_id, 0.0, []),
                                                      "stopped": True}}
            _log.info("execute_stopped", agent=agent_id)
            return True
        try:
            outputs = WORKERS[agent_id].run(state).get("outputs", [])
        except questions.NeedsInput as asked:
            handle.waiting_input = True
            for q in asked.questions:
                questions.ask(agent_id, run_id, seq, q)
            _log.info("execute_needs_input", agent=agent_id,
                      questions=[q.key for q in asked.questions])
            return False
        schemas = [o.get("schema") for o in outputs]
        tracing.set_attributes({tracing.OUTPUT_SCHEMAS: schemas})
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        handle.output_schemas = schemas
        handle.result = {"outputs": outputs, "phase": _phase(agent_id, elapsed_ms, outputs)}
    _log.info("execute_done", agent=agent_id, elapsed_ms=elapsed_ms, outputs=schemas)
    return True


def _compile(spec: WorkflowSpec, run_id: str, scope: str, goal: str, finished: set[int],
             pause_on_gate: bool, checkpointer: Any, held: set[str]) -> Any:
    deps = spec.dependencies()

    def node(step: WorkflowStep, seq: int) -> Any:
        def run(_state: _GraphState) -> dict:
            waiting = pause_on_gate and bool(runs.pending_approvals(run_id))
            if any(need in held for need in deps.get(step.id, [])):
                held.add(step.id)  # it needs a step that is waiting for an answer
            elif seq not in finished and not waiting:
                if not _run_step(spec, step, seq, run_id, scope, goal):
                    held.add(step.id)
            return {"visited": [step.id]}

        return run

    graph: Any = StateGraph(_GraphState)
    for seq, step in enumerate(spec.steps, start=1):
        graph.add_node(step.id, node(step, seq))
    needed = {need for needs in deps.values() for need in needs}
    for step_id, needs in deps.items():
        if needs:
            graph.add_edge(needs if len(needs) > 1 else needs[0], step_id)
        else:
            graph.add_edge(START, step_id)
        if step_id not in needed:
            graph.add_edge(step_id, END)
    return graph.compile(checkpointer=checkpointer)


def execute(run_id: str, spec: WorkflowSpec, scope: str, goal: str, *,
            pause_on_gate: bool = False, thread_id: str | None = None) -> Outcome:
    """Run the unfinished steps of `spec` in the current run. Agent errors propagate."""
    if not spec.steps:  # an ablation can remove every agent of a workflow
        return Outcome([], [], False)
    finished = set(runs.finished_steps(run_id))
    held: set[str] = set()
    graph = _compile(spec, run_id, scope, goal, finished, pause_on_gate,
                     shared_checkpointer() if thread_id else None, held)
    config: dict[str, Any] = {"recursion_limit": len(spec.steps) + 10}
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}
    graph.invoke({"visited": []}, config=config)

    results = runs.finished_steps(run_id)
    outputs: list[dict] = []
    phases: list[dict] = []
    for seq in sorted(results):
        outputs += results[seq].get("outputs", [])
        phases.append(results[seq]["phase"])
    if held:
        runs.mark_input_required(run_id)
        _log.info("run_input_required", workflow=spec.id, run_id=run_id, steps=sorted(held))
        return Outcome(outputs, phases, False, True, questions.list_open(run_id))
    paused = pause_on_gate and bool(runs.pending_approvals(run_id))
    if paused:
        runs.mark_waiting(run_id)
        _log.info("run_waiting", workflow=spec.id, run_id=run_id)
    return Outcome(outputs, phases, paused)


def resume_run(run_id: str) -> dict:
    """Continue a paused or interrupted run: finished steps are reused, the rest run now.

    Raises KeyError for an unknown run and runs.NotResumable if it cannot continue.
    """
    from ma_pmo.core import goals, scenarios

    run = runs.claim(run_id)
    finish = scenarios.finish_scenario if run["kind"] == "scenario" else goals.finish_goal
    with tracing.span(f"invoke_workflow {run['workflow'][:60]}", {
        tracing.OPERATION: "invoke_workflow", tracing.SCOPE: run["scope"], "ma_pmo.resumed": True,
    }), runs.attach(run_id):
        return finish(run_id, run["scope"])
