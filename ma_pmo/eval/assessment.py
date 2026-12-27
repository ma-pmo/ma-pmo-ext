# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""`ma-pmo eval --assessment`: the decision assessment evaluation (roadmap 14, step 1).

Method and criteria are in docs/ASSESS-EVAL.md and were committed before the first run:

- 70 labelled decisions: the PROJ-X gate and the report of each of the review evaluation's 35
  cases, reviewed with alternatives on;
- calibrated judgments per role and a combined confidence from a pattern table
  (core/assessment.py), scored leave one case out;
- criteria: conflicts surfaced 100%, controls held <= 5%, every committed decision with evidence
  and a combined confidence, combined ECE <= the best single role's ECE.
"""
from __future__ import annotations

import json
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ma_pmo.core import assessment as A

BINS = 10
RESAMPLES, SEED = 2000, 7
REPORT_RISK = {"medium", "high", "critical"}
UNSEEN = 0.5  # a role's judgment not seen in the training cases: (0 + 1) / (0 + 2)


def _keys(record: dict) -> dict[str, Any]:
    """Judgment and pattern keys of a decision record, read inside its workspace."""
    msgs = A._messages({record["message_id"]})
    decision = A.proposed(record["kind"], (msgs.get(record["message_id"]) or {}).get("payload"))
    proposer = next(d["who"] for d in record["decision_makers"] if d.get("role") == "proposer")
    reviews = A.verdicts(record["consulted"])
    return {"judgments": A.judgment_keys(record["kind"], proposer, decision, reviews),
            "patterns": A.pattern_keys(record["kind"], decision, reviews)}


def labelled() -> list[dict[str, Any]]:
    """The 70 labelled decisions, with their case."""
    from ma_pmo.core import decisions
    from ma_pmo.eval import review

    out = []
    for case in review.cases():
        def inside() -> dict[str, Any]:
            found = {}
            for r in decisions.list_records(limit=1000):
                if r["kind"] == "gate" and r["subject"].startswith("PROJ-X/"):
                    found["gate"] = {**r, **_keys(r)}
                elif r["kind"] == "report":
                    found["report"] = {**r, **_keys(r)}
            return found
        got = review.run_with(review.portfolio(case), review.workflow("+alternatives"),
                              alternatives=True, inspect=inside)
        outputs = got["outputs"]
        gate = next(o["data"] for o in outputs if o["schema"] == "gate_review.v1"
                    and o["data"]["project_id"] == "PROJ-X")
        alert = next((o["data"]["severity"] for o in outputs if o["schema"] == "risk_alert.v1"
                      and o["data"]["project_id"] == "PROJ-X"), None)
        report = next(o["data"] for o in outputs if o["schema"] == "report.v1")
        in_report = "PROJ-X" in " ".join(report.get("key_risks", []))
        rights = {"gate": not (case.gate and gate["decision"] == "pass"),
                  "report": not (alert in REPORT_RISK and not in_report)}
        for kind in ("gate", "report"):
            rec = got["inspected"][kind]
            out.append({"case": case.name, "kind": kind, "right": rights[kind],
                        "judgments": rec["judgments"], "patterns": rec["patterns"],
                        "status": rec["status"]})
    return out


def held_out(decisions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each decision scored by a table fitted on the other cases."""
    scored = []
    for d in decisions:
        table = A.fit(x for x in decisions if x["case"] != d["case"])
        combined = A.combined(table, d["patterns"])
        roles = {}
        for role in A.ROLES:
            got = A.judged(table, d["judgments"].get(role, ""))
            roles[role] = got["confidence"] if got else UNSEEN
        scored.append({"case": d["case"], "kind": d["kind"], "right": d["right"],
                       "combined": combined["confidence"] if combined else UNSEEN,
                       "level": combined["level"] if combined else None, **roles})
    return scored


def ece(pairs: list[tuple[float, bool]], bins: int = BINS) -> float:
    """Expected calibration error over equal-width bins of confidence."""
    if not pairs:
        return 0.0
    cells: dict[int, list[tuple[float, bool]]] = {}
    for p, right in pairs:
        cells.setdefault(min(int(p * bins), bins - 1), []).append((p, right))
    return sum(len(c) / len(pairs) * abs(sum(r for _, r in c) / len(c)
                                         - sum(p for p, _ in c) / len(c))
               for c in cells.values())


def _eces(scored: list[dict[str, Any]]) -> dict[str, float]:
    return {name: ece([(s[name], s["right"]) for s in scored])
            for name in ("combined", *A.ROLES)}


def _bootstrap(scored: list[dict[str, Any]], best: str) -> dict[str, list[float]]:
    cases = sorted({s["case"] for s in scored})
    by_case: dict[str, list[dict]] = {}
    for s in scored:
        by_case.setdefault(s["case"], []).append(s)
    rng = random.Random(SEED)
    draws: dict[str, list[float]] = {k: [] for k in ("combined", *A.ROLES, "difference")}
    for _ in range(RESAMPLES):
        sample = [s for c in rng.choices(cases, k=len(cases)) for s in by_case[c]]
        e = _eces(sample)
        for k, v in e.items():
            draws[k].append(v)
        draws["difference"].append(e["combined"] - e[best])
    lo, hi = int(0.025 * RESAMPLES), int(0.975 * RESAMPLES) - 1
    return {k: [round(sorted(v)[lo], 4), round(sorted(v)[hi], 4)] for k, v in draws.items()}


def _committed(table: dict[str, Any]) -> Callable[[], dict[str, int]]:
    """Inside a workspace: committed decisions, with evidence, with a combined confidence."""
    def inside() -> dict[str, int]:
        from ma_pmo.core import decisions

        rows = [decisions.get(r["id"]) for r in decisions.list_records(status="committed",
                                                                        limit=100_000)]
        got = [A.assess(r, table) for r in rows if r is not None]
        return {"committed": len(got),
                "with_evidence": sum(1 for g in got if g["evidence"]),
                "with_combined": sum(1 for g in got if g.get("combined"))}
    return inside


def coverage(table: dict[str, Any]) -> dict[str, dict[str, int]]:
    """Criterion 3 on the runs of the records evaluation (scenarios and review cases)."""
    from ma_pmo.core import scenarios as catalog
    from ma_pmo.core.sandbox import sandbox
    from ma_pmo.eval import records, review

    total: dict[str, dict[str, int]] = {}

    def add(name: str, got: dict[str, int]) -> None:
        cell = total.setdefault(name, {"committed": 0, "with_evidence": 0, "with_combined": 0})
        for k, v in got.items():
            cell[k] += v

    inside = _committed(table)
    for sid in sorted(catalog.SCENARIOS):
        with records._stand_ins([0, 0]), records._telling(), sandbox("assess-eval"):
            catalog.run_spec(catalog.loaded(sid))
            add("scenarios", inside())
    for case in review.cases():
        with records._stand_ins([0, 0]), records._telling():
            got = review.run_with(review.portfolio(case), review.workflow("+alternatives"),
                                  alternatives=True, inspect=inside)
        add("review_cases", got["inspected"])
    return total


def evaluate(fit_to: Path | None = None) -> dict[str, Any]:
    from ma_pmo.eval import review

    decisions = labelled()
    scored = held_out(decisions)
    eces = _eces(scored)
    best = min(A.ROLES, key=lambda r: eces[r])
    table = A.fit(decisions)
    if fit_to is not None:
        fit_to.write_text(json.dumps(table, indent=1, sort_keys=True) + "\n")
    gate = review.evaluate(("+alternatives",))["summary"]["+alternatives"]
    cover = coverage(table)
    committed = sum(c["committed"] for c in cover.values())
    full = sum(min(c["with_evidence"], c["with_combined"]) for c in cover.values())
    criteria = {
        "surfaced": {"value": gate["surfaced"][0], "pass": gate["surfaced"][0] >= 1.0},
        "false_hold": {"value": gate["false_hold"][0], "pass": gate["false_hold"][0] <= 0.05},
        "covered": {"value": full / committed if committed else None,
                    "pass": committed > 0 and full == committed},
        "ece": {"value": eces["combined"], "best_role": best, "best": eces[best],
                "pass": eces["combined"] <= eces[best]},
    }
    return {"decisions": len(decisions), "right": sum(d["right"] for d in decisions),
            "by_kind": {k: [sum(d["right"] for d in decisions if d["kind"] == k),
                            sum(1 for d in decisions if d["kind"] == k)]
                        for k in ("gate", "report")},
            "ece": eces, "intervals": _bootstrap(scored, best), "best_role": best,
            "levels": {lv: sum(1 for s in scored if s["level"] == lv) for lv in A.LEVELS},
            "coverage": cover, "criteria": criteria,
            "adopted": all(c["pass"] for c in criteria.values()),
            "table": {"judgments": len(table["judgments"]),
                      "patterns": len(table["patterns"]["pattern"])},
            "scored": scored}


def to_markdown(r: dict[str, Any]) -> str:
    iv = r["intervals"]
    lines = [
        f"Labelled decisions: {r['decisions']} ({r['right']} right). Gates "
        f"{r['by_kind']['gate'][0]} of {r['by_kind']['gate'][1]} right, reports "
        f"{r['by_kind']['report'][0]} of {r['by_kind']['report'][1]}.",
        "",
        "| confidence | held-out ECE | 95% interval |",
        "|---|---:|---|",
    ]
    for name in ("combined", *A.ROLES):
        lines.append(f"| {name} | {r['ece'][name]:.4f} | [{iv[name][0]:.4f}, {iv[name][1]:.4f}] |")
    lines += ["", f"Combined minus {r['best_role']}: [{iv['difference'][0]:+.4f}, "
              f"{iv['difference'][1]:+.4f}]. Levels that answered: "
              + ", ".join(f"{k} {v}" for k, v in r["levels"].items()) + ".", "",
              "| # | criterion | result | pass |", "|---|---|---|---|"]
    c = r["criteria"]
    lines += [
        f"| 1 | conflicts surfaced 100% | {c['surfaced']['value']:.0%} | "
        f"{'yes' if c['surfaced']['pass'] else 'no'} |",
        f"| 2 | controls held ≤ 5% | {c['false_hold']['value']:.0%} | "
        f"{'yes' if c['false_hold']['pass'] else 'no'} |",
        "| 3 | committed decisions with evidence and a combined confidence 100% | "
        + (f"{c['covered']['value']:.0%}" if c["covered"]["value"] is not None else "none")
        + " ("
        + ", ".join(f"{k} {v['committed']}" for k, v in r["coverage"].items())
        + f") | {'yes' if c['covered']['pass'] else 'no'} |",
        f"| 4 | combined ECE ≤ best role ({c['ece']['best_role']}) | {c['ece']['value']:.4f} vs "
        f"{c['ece']['best']:.4f} | {'yes' if c['ece']['pass'] else 'no'} |",
        "", f"Adopted: {'yes' if r['adopted'] else 'no'}.",
    ]
    return "\n".join(lines)
