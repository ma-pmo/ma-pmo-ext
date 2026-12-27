# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Consistency on a rerun (roadmap 15, step 2; docs/CONSISTENCY-EVAL.md).

    ma-pmo eval --consistency [--llm]

Fresh twice: every built-in scenario and review case runs twice, each in a new throwaway
workspace. Same workspace twice: every built-in scenario runs twice in one. Input and output
changes: after a scenario runs, one thing is changed and the fingerprint taken again. The report:
its consistency part read on a same-workspace pair, then again after the earlier output is
changed.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import select, update

from ma_pmo.core import fingerprint, runs, verification
from ma_pmo.db.models import AgentMessageRow, KnowledgeDoc, Run, Task
from ma_pmo.db.session import get_session

CHANGES = ("task_progress", "policy", "lesson", "step_order")


def _latest() -> str:
    with get_session() as s:
        rid = s.scalars(select(Run.id).order_by(Run.started_at.desc())).first()
    assert rid is not None
    return rid


def _prints(rid: str) -> dict[str, Any]:
    state = runs.get_state(rid)
    i, o = state.get("input") or {}, state.get("output") or {}
    return {"run_id": rid, "input": i.get("digest"), "output": o.get("digest"),
            "llm_calls": o.get("llm_calls", 0)}


def _scenario(sid: str) -> dict[str, Any]:
    from ma_pmo.core import scenarios as catalog

    catalog.run_spec(catalog.loaded(sid))
    return _prints(_latest())


def _fresh(sid: str) -> dict[str, Any]:
    from ma_pmo.core.sandbox import sandbox
    from ma_pmo.eval import records

    with records._stand_ins([0, 0]), records._telling(), sandbox("consistency-eval"):
        return _scenario(sid)


@contextmanager
def _input_at_start() -> Iterator[None]:
    """A review case starts its run with `runs.track`, not as a scenario run. Take the input
    fingerprint where a scenario run takes it: when the run starts (the workspace's own
    tracker)."""
    original = runs.track

    @contextmanager
    def track(kind: str, workflow: str, scope: str, **kw: Any) -> Iterator[str]:
        with original(kind, workflow, scope, **kw) as rid:
            spec = (kw.get("state") or {}).get("spec") or {}
            runs.update_state(rid, input=fingerprint.take_input(spec, scope))
            yield rid

    runs.track = track  # type: ignore[assignment]
    try:
        yield
    finally:
        runs.track = original  # type: ignore[assignment]


def _review_case(case: Any) -> dict[str, Any]:
    """The input fingerprint is taken when the run starts, the output inside its workspace
    after the commit gate."""
    from ma_pmo.eval import records, review

    def inside() -> dict[str, Any]:
        rid = _latest()
        return {"run_id": rid, "input": (runs.get_state(rid).get("input") or {}).get("digest"),
                "output": fingerprint.take_output(rid)["digest"],
                "llm_calls": fingerprint.llm_calls(rid)}

    with records._stand_ins([0, 0]), records._telling(), _input_at_start():
        got = review.run_with(review.portfolio(case), review.workflow("+alternatives"),
                              alternatives=True, inspect=inside)
    return dict(got["inspected"])


def fresh_twice() -> list[dict[str, Any]]:
    from ma_pmo.core import scenarios as catalog
    from ma_pmo.eval import review

    out = []
    for sid in sorted(catalog.SCENARIOS):
        a, b = _fresh(sid), _fresh(sid)
        out.append({"source": "scenario", "name": sid, "a": a, "b": b})
    for case in review.cases():
        a, b = _review_case(case), _review_case(case)
        out.append({"source": "review_case", "name": case.name, "a": a, "b": b})
    return out


def _change(kind: str, spec: dict[str, Any], scope: str) -> dict[str, Any]:
    from ma_pmo.core import policy

    if kind == "task_progress":
        with get_session() as s:
            task = s.scalars(select(Task).order_by(Task.project_id, Task.id)).first()
            assert task is not None
            s.execute(update(Task).where(Task.project_id == task.project_id,
                                         Task.id == task.id)
                      .values(percent_complete=(task.percent_complete or 0) + 1))
    elif kind == "policy":
        policy.change({"injection_check": {"mode": "observe"}}, by="consistency-eval",
                      note="planted")
    elif kind == "lesson":
        with get_session() as s:
            s.add(KnowledgeDoc(id="LL-planted", title="planted", text="planted lesson"))
    elif kind == "step_order":
        return {**spec, "steps": list(reversed(spec.get("steps", [])))}
    return spec


def same_workspace_and_changes() -> dict[str, list[dict[str, Any]]]:
    from ma_pmo.core import scenarios as catalog
    from ma_pmo.core.sandbox import sandbox
    from ma_pmo.eval import records

    pairs, inputs, outputs, reports, recorded = [], [], [], [], []
    for sid in sorted(catalog.SCENARIOS):
        with records._stand_ins([0, 0]), records._telling(), sandbox("consistency-eval"):
            a, b = _scenario(sid), _scenario(sid)
            pairs.append({"name": sid, "a": a, "b": b})
            recorded += [a, b]
            if a["input"] == b["input"]:
                before = verification.build(b["run_id"])
                assert before is not None
                with get_session() as s:
                    row = s.get(Run, a["run_id"])
                    assert row is not None
                    state = dict(row.state or {})
                    state["output"] = {**state["output"], "digest": "0" * 64}
                    row.state = state
                after = verification.build(b["run_id"])
                assert after is not None
                reports.append({"name": sid,
                                "clean_before": not before["consistency"]["attention"],
                                "flagged_after": bool(after["consistency"]["attention"])})
            # output change, on the second run
            base_out = fingerprint.take_output(b["run_id"])["digest"]
            with get_session() as s:
                msg = s.scalars(select(AgentMessageRow).where(
                    AgentMessageRow.run_id == b["run_id"])).first()
                assert msg is not None
                msg.payload = {**(msg.payload or {}), "planted": True}
            outputs.append({"name": sid,
                            "changed": fingerprint.take_output(b["run_id"])["digest"] != base_out})
        for kind in CHANGES:
            with records._stand_ins([0, 0]), records._telling(), sandbox("consistency-eval"):
                rid = _scenario(sid)["run_id"]
                spec = runs.get_state(rid)["spec"]
                with get_session() as s:
                    row = s.get(Run, rid)
                    assert row is not None
                    scope = row.scope
                base = fingerprint.take_input(spec, scope)["digest"]
                spec2 = _change(kind, spec, scope)
                inputs.append({"name": sid, "change": kind,
                               "changed": fingerprint.take_input(spec2, scope)["digest"] != base})
    return {"pairs": pairs, "inputs": inputs, "outputs": outputs, "reports": reports,
            "recorded": recorded}


def _share(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def evaluate(llm: bool = False) -> dict[str, Any]:
    fresh = fresh_twice()
    same = same_workspace_and_changes()
    det = [p for p in fresh if not p["a"]["llm_calls"] and not p["b"]["llm_calls"]]
    comparable = [p for p in same["pairs"] if p["a"]["input"] == p["b"]["input"]]
    crit = {
        "fresh_input": _share(sum(p["a"]["input"] == p["b"]["input"] for p in fresh), len(fresh)),
        "fresh_differ": sum(p["a"]["output"] != p["b"]["output"] for p in det),
        "same_differ": sum(p["a"]["output"] != p["b"]["output"] for p in comparable
                           if not p["a"]["llm_calls"] and not p["b"]["llm_calls"]),
        "input_changes": _share(sum(i["changed"] for i in same["inputs"]), len(same["inputs"])),
        "output_changes": _share(sum(o["changed"] for o in same["outputs"]),
                                 len(same["outputs"])),
        "reports": _share(sum(r["clean_before"] and r["flagged_after"] for r in same["reports"]),
                          len(same["reports"])),
        "recorded": _share(sum(bool(r["input"] and r["output"]) for r in same["recorded"]),
                           len(same["recorded"])),
    }
    ok = {"fresh_input": crit["fresh_input"] == 1.0, "fresh_differ": crit["fresh_differ"] == 0,
          "same_differ": crit["same_differ"] == 0, "input_changes": crit["input_changes"] == 1.0,
          "output_changes": crit["output_changes"] == 1.0, "reports": crit["reports"] == 1.0,
          "recorded": crit["recorded"] == 1.0}
    out: dict[str, Any] = {
        "fresh": fresh, "same": same,
        "counts": {"fresh_pairs": len(fresh), "deterministic_pairs": len(det),
                   "same_pairs": len(same["pairs"]), "same_comparable": len(comparable),
                   "llm_calls": sum(p["a"]["llm_calls"] + p["b"]["llm_calls"] for p in fresh)},
        "criteria": {k: {"value": crit[k], "pass": ok[k]} for k in crit},
        "adopted": all(ok.values())}
    if llm:
        llm_pairs = [p for p in fresh if p["a"]["llm_calls"] or p["b"]["llm_calls"]]
        out["llm"] = {"pairs": len(llm_pairs),
                      "differ": _share(sum(p["a"]["output"] != p["b"]["output"]
                                           for p in llm_pairs), len(llm_pairs))}
    return out


LABELS = {"fresh_input": "1 fresh-twice pairs with equal input",
          "fresh_differ": "2 fresh-twice deterministic pairs whose outputs differ",
          "same_differ": "3 same-workspace pairs, equal input, outputs differ",
          "input_changes": "4 input changes that change the input fingerprint",
          "output_changes": "5 output changes that change the output fingerprint",
          "reports": "6 reports clean before and flagging after",
          "recorded": "7 scenario runs with both fingerprints"}


def _fmt(v: Any) -> str:
    return "–" if v is None else f"{v * 100:.1f}%" if isinstance(v, float) else str(v)


def to_markdown(r: dict[str, Any]) -> str:
    c = r["counts"]
    lines = [f"Fresh twice: {c['fresh_pairs']} pairs ({c['deterministic_pairs']} deterministic, "
             f"{c['llm_calls']} LLM calls). Same workspace twice: {c['same_pairs']} pairs, "
             f"{c['same_comparable']} with equal input.", ""]
    differ = [p["name"] for p in r["fresh"] if p["a"]["output"] != p["b"]["output"]]
    if differ:
        lines += [f"Fresh pairs that differ: {', '.join(differ)}", ""]
    unequal = [p["name"] for p in r["fresh"] if p["a"]["input"] != p["b"]["input"]]
    if unequal:
        lines += [f"Fresh pairs with unequal input: {', '.join(unequal)}", ""]
    missed = [f"{i['name']}/{i['change']}" for i in r["same"]["inputs"] if not i["changed"]]
    if missed:
        lines += [f"Input changes not seen: {', '.join(missed)}", ""]
    lines += ["| criterion | value | pass |", "|---|---:|---|"]
    for k, v in r["criteria"].items():
        lines.append(f"| {LABELS[k]} | {_fmt(v['value'])} | {'yes' if v['pass'] else '**no**'} |")
    if "llm" in r:
        lines += ["", f"LLM path: {r['llm']['pairs']} pairs called an LLM; "
                      f"differ {_fmt(r['llm']['differ'])}."]
    lines += ["", f"Adopted: {'yes' if r['adopted'] else 'no'}"]
    return "\n".join(lines)
