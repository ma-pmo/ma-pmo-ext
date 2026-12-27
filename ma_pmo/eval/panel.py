# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The assessment panel's evaluation (roadmap 14, step 3; docs/PANEL-EVAL.md).

    ma-pmo eval --panel

Runs every built-in scenario on the demo data and the review evaluation's labelled cases (review,
the commit gate and alternatives on), as the records evaluation does, on the deterministic path.
Inside each throwaway workspace it reads the panel of every decision record and the report line
of every approval review held, and counts what the eight criteria ask.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select

from ma_pmo.core import assessment, decisions

COUNTS = ("records", "panels", "conflict_agrees", "alternatives", "alt_answered",
          "other_confidence", "cited", "found", "rows_changed", "held", "held_named")
CONFIDENCE_KEYS = {"confidence", "calibrated", "combined", "stated_confidence", "probability"}


def _confidences(value: Any) -> int:
    """Keys that carry a confidence anywhere in a panel, outside the alternatives' risk."""
    if isinstance(value, dict):
        return sum((k in CONFIDENCE_KEYS) + _confidences(v) for k, v in value.items()
                   if k != "alternatives")
    if isinstance(value, list):
        return sum(_confidences(v) for v in value)
    return 0


def _rows() -> dict[str, int]:
    from ma_pmo.db.models import Base
    from ma_pmo.db.session import get_session

    with get_session() as s:
        return {t.name: s.scalar(select(func.count()).select_from(t)) or 0
                for t in Base.metadata.sorted_tables}


def _answered(alt: dict[str, Any]) -> bool:
    risk = alt.get("risk") or {}
    return risk.get("now") is not None or bool(risk.get("reason"))


def _held_lines() -> tuple[int, int]:
    """Approvals held by a challenge, and those whose report line names every challenged
    constraint."""
    from ma_pmo.core.hitl import list_pending
    from ma_pmo.reports import facts, render

    held = named = 0
    for item in list_pending():
        challenges = (item.get("review") or {}).get("challenges") or []
        if not challenges:
            continue
        held += 1
        scope = (item.get("task_ref") or "").split("/", 1)[0]
        fact = next((f for f in facts._approvals(scope, None)
                     if f.approval_id == item["approval_id"]), None)
        line = render._held(fact) if fact is not None else ""
        named += all(c["constraint"] in line for c in challenges if c.get("constraint"))
    return held, named


def inspect() -> dict[str, int]:
    """Inside a workspace, after its run."""
    out = dict.fromkeys(COUNTS, 0)
    before = _rows()
    for row in decisions.list_records(limit=100_000):
        out["records"] += 1
        record = decisions.get(row["id"])
        try:
            got = assessment.panel(record) if record is not None else None
        except Exception:  # noqa: BLE001  (criterion 1 counts it)
            got = None
        if got is None or record is None:
            continue
        out["panels"] += 1
        challenged = any(c.get("verdict") == "CHALLENGE" for c in record["consulted"])
        out["conflict_agrees"] += got["conflict"]["any"] == challenged
        out["alternatives"] += len(got["alternatives"])
        out["alt_answered"] += sum(_answered(a) for a in got["alternatives"])
        out["other_confidence"] += _confidences(got) > 0
        checked = [e for e in got["evidence"] if e.get("kind") in ("message", "knowledge")]
        out["cited"] += len(checked)
        out["found"] += sum(e["resolves"] is True for e in checked)
    after = _rows()
    out["rows_changed"] = sum(abs(after[t] - before.get(t, 0)) for t in after)
    out["held"], out["held_named"] = _held_lines()
    return out


def _add(total: dict[str, int], got: dict[str, int]) -> None:
    for k, v in got.items():
        total[k] = total.get(k, 0) + v


def scenarios() -> dict[str, int]:
    from ma_pmo.core import scenarios as catalog
    from ma_pmo.core.sandbox import sandbox
    from ma_pmo.eval import records

    total: dict[str, int] = dict.fromkeys(COUNTS, 0)
    for sid in sorted(catalog.SCENARIOS):
        with records._stand_ins([0, 0]), records._telling(), sandbox("panel-eval"):
            catalog.run_spec(catalog.loaded(sid))
            _add(total, inspect())
    return total


def review_cases(run: Callable[..., dict[str, Any]] | None = None) -> dict[str, int]:
    from ma_pmo.eval import records, review

    run = run or review.run_with
    total: dict[str, int] = dict.fromkeys(COUNTS, 0)
    for case in review.cases():
        with records._stand_ins([0, 0]), records._telling():
            got = run(review.portfolio(case), review.workflow("+alternatives"),
                      alternatives=True, inspect=inspect)
        _add(total, got["inspected"])
    return total


def _share(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def criteria(totals: dict[str, int], gate: dict[str, Any]) -> dict[str, dict[str, Any]]:
    t = totals
    rows = [
        ("panel", _share(t["panels"], t["records"]), lambda v: v == 1.0),
        ("conflict", _share(t["conflict_agrees"], t["panels"]), lambda v: v == 1.0),
        ("surfaced", gate["surfaced"][0], lambda v: v >= 1.0),
        ("false_hold", gate["false_hold"][0], lambda v: v <= 0.05),
        ("alt_answered", _share(t["alt_answered"], t["alternatives"]), lambda v: v == 1.0),
        ("other_confidence", t["other_confidence"], lambda v: v == 0),
        ("found", _share(t["found"], t["cited"]), lambda v: v == 1.0),
        ("rows_changed", t["rows_changed"], lambda v: v == 0),
        ("held_named", _share(t["held_named"], t["held"]), lambda v: v == 1.0),
    ]
    return {name: {"value": v, "pass": v is not None and bool(ok(v))} for name, v, ok in rows}


def evaluate() -> dict[str, Any]:
    from ma_pmo.eval import review

    parts = {"scenarios": scenarios(), "review_cases": review_cases()}
    totals = dict.fromkeys(COUNTS, 0)
    for got in parts.values():
        _add(totals, got)
    gate = review.evaluate(("+alternatives",))["summary"]["+alternatives"]
    crit = criteria(totals, gate)
    return {"parts": parts, "totals": totals, "criteria": crit,
            "adopted": all(c["pass"] for c in crit.values())}


LABELS = {
    "panel": "1 records with a panel",
    "conflict": "2 panels whose conflict agrees with the record",
    "surfaced": "3 review evaluation: conflicts surfaced",
    "false_hold": "3 review evaluation: controls held",
    "alt_answered": "4 alternatives with a risk number or a reason",
    "other_confidence": "5 panels with a confidence other than an alternative's risk",
    "found": "6 cited messages and lessons found",
    "rows_changed": "7 rows changed by reading every panel",
    "held_named": "8 held approvals whose report line names the challenged constraints",
}


def _fmt(v: Any) -> str:
    if v is None:
        return "–"
    return f"{v * 100:.1f}%" if isinstance(v, float) else str(v)


def to_markdown(r: dict[str, Any]) -> str:
    lines = ["| part | " + " | ".join(COUNTS) + " |", "|---|" + "---:|" * len(COUNTS)]
    for name, got in r["parts"].items():
        lines.append(f"| {name} | " + " | ".join(str(got[k]) for k in COUNTS) + " |")
    lines += ["", "| criterion | value | pass |", "|---|---:|---|"]
    for name, c in r["criteria"].items():
        ok = "yes" if c["pass"] else "**no**"
        lines.append(f"| {LABELS[name]} | {_fmt(c['value'])} | {ok} |")
    lines += ["", f"Adopted: {'yes' if r['adopted'] else 'no'}"]
    return "\n".join(lines)
