# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Recovering from a failed step (roadmap 15, step 3; docs/RECOVERY-EVAL.md).

    ma-pmo eval --recovery

For every built-in scenario, the first and the last step of its workflow get each of five faults
planted in the step's agent. Every case and every clean reference run has a new throwaway
workspace. Runs that fail are then resumed without the fault.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import func, select

from ma_pmo.core import fingerprint, recovery, runs
from ma_pmo.db.models import AgentMessageRow, Allocation, Approval, KpiEvent, Report, Risk, Run
from ma_pmo.db.session import get_session

FAULTS = ("transient_once_after", "transient_once_before", "transient_always",
          "permanent_after", "permanent_before")
FAILING = ("transient_always", "permanent_after", "permanent_before")


def _rows() -> dict[str, Any]:
    with get_session() as s:
        allocations = sorted((a.project_id, a.resource_id, a.week, a.hours)
                             for a in s.scalars(select(Allocation)))
        return {"risks": s.scalar(select(func.count()).select_from(Risk)),
                "reports": s.scalar(select(func.count()).select_from(Report)),
                "kpis": s.scalar(select(func.count()).select_from(KpiEvent)),
                "allocations": fingerprint.digest(allocations)}


def _latest() -> str:
    with get_session() as s:
        rid = s.scalars(select(Run.id).order_by(Run.started_at.desc())).first()
    assert rid is not None
    return rid


def _run(sid: str) -> tuple[str, bool]:
    from ma_pmo.core import scenarios as catalog

    try:
        catalog.run_spec(catalog.loaded(sid))
        return _latest(), True
    except Exception:  # noqa: BLE001  (a failed run is a result here)
        return _latest(), False


@contextmanager
def _workspace() -> Iterator[None]:
    from ma_pmo.core.sandbox import sandbox
    from ma_pmo.eval import records

    with records._stand_ins([0, 0]), records._telling(), sandbox("recovery-eval"):
        yield


def _ids(journal: list[dict[str, Any]]) -> set[tuple[str, str]]:
    out = set()
    for e in journal:
        if e["kind"] == "allocations":
            out.add(("allocations", ",".join(e["projects"])))
        else:
            out.add((e["kind"], str(e["id"])))
    return out


def _undone_ok(journal: list[dict[str, Any]]) -> bool:
    """Nothing the attempt wrote is live any more."""
    with get_session() as s:
        for e in journal:
            if e["kind"] == "message":
                row = s.get(AgentMessageRow, e["id"])
                if row is None or not str(row.dedupe_key or "").startswith(runs.UNDONE):
                    return False
                if s.scalar(select(func.count()).select_from(Approval).where(
                        Approval.message_id == e["id"], Approval.decision == "pending")):
                    return False
            elif e["kind"] in ("kpi", "risk", "report"):
                table: Any = {"kpi": KpiEvent, "risk": Risk, "report": Report}[e["kind"]]
                if s.get(table, e["id"]) is not None:
                    return False
            elif e["kind"] == "allocations":
                now = sorted((a.project_id, a.resource_id, a.week, a.hours)
                             for a in s.scalars(select(Allocation).where(
                                 Allocation.project_id.in_(e["projects"]))))
                before = sorted((a["project_id"], a["resource_id"], a["week"], a["hours"])
                                for a in e["before"])
                if now != before:
                    return False
    return True


class _Planted:
    """A fault around one step's agent; `attempts` keeps each attempt's journal."""

    def __init__(self, agent: str, seq: int, fault: str) -> None:
        self.agent, self.seq, self.fault = agent, seq, fault
        self.active = True
        self.attempts: list[list[dict[str, Any]]] = []
        self.checks: list[bool] = []  # an earlier attempt fully undone, seen at the next one

    def _fails(self) -> bool:
        return self.active and (len(self.attempts) == 1 or "once" not in self.fault)

    def _error(self) -> Exception:
        return TimeoutError("planted") if self.fault.startswith("transient") \
            else ValueError("planted")

    def wrap(self, real: Callable[[Any], Any]) -> Callable[[Any], Any]:
        def run(state: Any) -> Any:
            if not self.active or runs.current_step_seq() != self.seq:
                return real(state)
            if self.attempts:
                self.checks.append(_undone_ok(self.attempts[-1]))
            handle = runs._current_step.get()
            journal = handle.journal if handle is not None else []
            self.attempts.append(journal)
            if self.fault.endswith("before") and self._fails():
                raise self._error()
            out = real(state)
            if self._fails():
                raise self._error()
            return out

        return run


@contextmanager
def _planted(p: _Planted) -> Iterator[None]:
    from ma_pmo.agents import registry

    agent = registry.get(p.agent)
    real = agent.run
    agent.run = p.wrap(real)  # type: ignore[method-assign,assignment]
    try:
        yield
    finally:
        del agent.run  # type: ignore[method-assign]


def _attempts(run_id: str, seq: int) -> int:
    return int(runs.step_states(run_id).get(seq, {}).get("attempts", 0))


def _records_match(run_id: str, journals: list[list[dict[str, Any]]]) -> list[bool]:
    """Per failed attempt: a recovery record names exactly what that attempt wrote."""
    recs = recovery.recovered(run_id)
    out = []
    for i, journal in enumerate(journals, start=1):
        rec = next((r for r in recs if (r.get("outcome") or {}).get("attempt") == i), None)
        if rec is None:
            out.append(False)
            continue
        named = set()
        for c in rec.get("consequences") or []:
            u = c.get("undone")
            if u:
                named.add(("allocations", ",".join(u["projects"])) if u["kind"] == "allocations"
                          else (u["kind"], str(u["id"])))
        out.append(named == _ids(journal))
    return out


def clean(sid: str) -> dict[str, Any]:
    with _workspace():
        rid, ok = _run(sid)
        steps = runs.step_states(rid)
        return {"name": sid, "ok": ok, "output": (runs.get_state(rid).get("output") or {})
                .get("digest"), "rows": _rows(),
                "one_attempt": all(s["attempts"] == 1 for s in steps.values()),
                "records": len(recovery.recovered(rid))}


def case(sid: str, seq: int, agent: str, fault: str, ref: dict[str, Any]) -> dict[str, Any]:
    from ma_pmo.core.executor import resume_run

    p = _Planted(agent, seq, fault)
    with _workspace(), _planted(p):
        rid, ok = _run(sid)
        failed_journals = p.attempts if not ok else p.attempts[:-1]
        undone = list(p.checks) + ([_undone_ok(p.attempts[-1])] if not ok and p.attempts else [])
        out: dict[str, Any] = {
            "name": sid, "seq": seq, "agent": agent, "fault": fault, "succeeded": ok,
            "attempts": _attempts(rid, seq),
            "same_output": (runs.get_state(rid).get("output") or {}).get("digest")
            == ref["output"] if ok else None,
            "same_rows": _rows() == ref["rows"] if ok else None,
            "undone": undone, "records": _records_match(rid, failed_journals)}
        if not ok:
            p.active = False
            try:
                resume_run(rid)
                resumed = (runs.get_run(rid) or {}).get("status") == runs.SUCCEEDED
            except Exception:  # noqa: BLE001
                resumed = False
            out["resumed"] = {"succeeded": resumed,
                              "same_output": (runs.get_state(rid).get("output") or {})
                              .get("digest") == ref["output"],
                              "same_rows": _rows() == ref["rows"]}
        return out


@contextmanager
def _no_wait() -> Iterator[None]:
    from ma_pmo.core.config import get_settings

    settings = get_settings()
    wait = settings.step_retry_wait_s
    settings.step_retry_wait_s = 0
    try:
        yield
    finally:
        settings.step_retry_wait_s = wait


def _share(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def evaluate() -> dict[str, Any]:
    from ma_pmo.core import scenarios as catalog
    from ma_pmo.core.config import get_settings

    retries = get_settings().step_retries
    refs, cases = {}, []
    with _no_wait():
        for sid in sorted(catalog.SCENARIOS):
            refs[sid] = clean(sid)
            steps = catalog.loaded(sid).steps
            places = sorted({1, len(steps)}) if steps else []
            for seq in places:
                for fault in FAULTS:
                    cases.append(case(sid, seq, steps[seq - 1].agent, fault, refs[sid]))
    once = [c for c in cases if "once" in c["fault"]]
    always = [c for c in cases if c["fault"] == "transient_always"]
    permanent = [c for c in cases if c["fault"].startswith("permanent")]
    failed = [c for c in cases if not c["succeeded"]]
    undone = [u for c in cases for u in c["undone"]]
    named = [r for c in cases for r in c["records"]]
    crit = {
        "once": _share(sum(c["succeeded"] and c["same_output"] and c["same_rows"]
                           for c in once), len(once)),
        "undone": _share(sum(undone), len(undone)),
        "permanent_retried": sum(c["attempts"] > 1 for c in permanent),
        "always": _share(sum(not c["succeeded"] and c["attempts"] == 1 + retries
                             for c in always), len(always)),
        "resumed": _share(sum(c["resumed"]["succeeded"] and c["resumed"]["same_output"]
                              and c["resumed"]["same_rows"] for c in failed), len(failed)),
        "records": _share(sum(named), len(named)),
        "clean": _share(sum(r["ok"] and r["one_attempt"] and not r["records"]
                            for r in refs.values()), len(refs)),
    }
    ok = {"once": crit["once"] == 1.0, "undone": crit["undone"] == 1.0,
          "permanent_retried": crit["permanent_retried"] == 0, "always": crit["always"] == 1.0,
          "resumed": crit["resumed"] == 1.0, "records": crit["records"] == 1.0,
          "clean": crit["clean"] == 1.0}
    return {"refs": refs, "cases": cases,
            "counts": {"scenarios": len(refs), "cases": len(cases), "failed_runs": len(failed),
                       "failed_attempts": len(undone), "retries": retries},
            "criteria": {k: {"value": crit[k], "pass": ok[k]} for k in crit},
            "adopted": all(ok.values())}


LABELS = {"once": "1 transient-once cases ending like the clean run",
          "undone": "2 failed attempts fully undone",
          "permanent_retried": "3 permanent faults retried",
          "always": "4 transient-always cases failing after 1 + retries attempts",
          "resumed": "5 failed runs resumed to the clean run's result",
          "records": "6 failed attempts with a record naming all that was undone",
          "clean": "7 clean runs with one attempt per step and no recovery record"}


def _fmt(v: Any) -> str:
    return "-" if v is None else f"{v * 100:.1f}%" if isinstance(v, float) else str(v)


def to_markdown(r: dict[str, Any]) -> str:
    c = r["counts"]
    lines = [f"{c['scenarios']} scenarios, {c['cases']} cases, {c['failed_runs']} failed runs, "
             f"{c['failed_attempts']} failed attempts (retries: {c['retries']}).", ""]
    misses = []
    for x in r["cases"]:
        bad = []
        if "once" in x["fault"] and not (x["succeeded"] and x["same_output"] and x["same_rows"]):
            bad.append(f"ended ok={x['succeeded']} output={x['same_output']} "
                       f"rows={x['same_rows']}")
        if not all(x["undone"]):
            bad.append("not fully undone")
        if not all(x["records"]):
            bad.append("record does not match")
        if "resumed" in x and not all(x["resumed"].values()):
            bad.append(f"resume {x['resumed']}")
        if bad:
            misses.append(f"- {x['name']} step {x['seq']} ({x['agent']}) {x['fault']}: "
                          + "; ".join(bad))
    if misses:
        lines += ["Cases that missed:", *misses[:40], ""]
    lines += ["| criterion | value | pass |", "|---|---:|---|"]
    for k, v in r["criteria"].items():
        lines.append(f"| {LABELS[k]} | {_fmt(v['value'])} | {'yes' if v['pass'] else '**no**'} |")
    lines += ["", f"Adopted: {'yes' if r['adopted'] else 'no'}"]
    return "\n".join(lines)
