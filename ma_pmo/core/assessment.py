# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Decision assessment (roadmap 14, step 1; docs/ASSESS-EVAL.md): who judged a decision, on what
evidence, whether they disagree, and how sure the judgments together make it.

Every agent states a confidence, but outside A4 it is a constant. Here each judgment gets a
**calibrated** confidence: the share of labelled decisions that were right among those with the
same judgment. The **combined** confidence is the share right among labelled decisions with the
same pattern of judgments (decision kind, the proposer's decision, and the set of (role, verdict)
pairs). The reviewers apply the same rules, so their verdicts are not independent; multiplying
their odds would count the same evidence twice. With fewer than `MIN_COUNT` decisions in a pattern
it falls back to coarser levels, as A4's confidence table does.

The table is fitted by `ma-pmo eval --assessment --fit FILE` on the labelled decisions of the
review evaluation. Reading an assessment changes nothing.

`panel` is what the product shows (roadmap 14, step 3; docs/PANEL-EVAL.md): the same parts
without any confidence of its own, since neither the combined nor the per-judgment calibrated
confidence was adopted.

Not in the product: the first run of the evaluation missed criterion 4 (the combined confidence's
ECE was above the proposer's), so no table is bundled and no route serves `assess`
(docs/ASSESS-EVAL.md).
"""
from __future__ import annotations

import json
import math
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import select

FORMAT = "ma-pmo-decision-assessment/1"
MIN_COUNT = 5
LEVELS = ("pattern", "challenged", "kind", "all")
ROLES = ("proposer", "builder", "dedicated")


# ---- what a decision record says -------------------------------------------------------------

def verdicts(consulted: Iterable[dict]) -> dict[tuple[str, str], str]:
    """(agent, role) -> CHALLENGE if any of its verdicts challenges, else VERIFIED. Offered
    alternatives are not verdicts."""
    out: dict[tuple[str, str], str] = {}
    for c in consulted:
        v = c.get("verdict")
        if v not in ("CHALLENGE", "VERIFIED"):
            continue
        key = (c["who"], c["role"])
        out[key] = "CHALLENGE" if v == "CHALLENGE" or out.get(key) == "CHALLENGE" else v
    return out


def proposed(kind: str, payload: dict | None) -> str:
    """The proposer's decision as a judgment value: pass/fail/conditional for a gate."""
    data = (payload or {}).get("data") or {}
    return str(data.get("decision") or "-") if kind == "gate" else "-"


def judgment_keys(kind: str, proposer: str, decision: str,
                  reviews: dict[tuple[str, str], str]) -> dict[str, str]:
    """role -> the key of its calibrated judgment."""
    keys = {"proposer": f"{kind}|{proposer}|proposer|{decision}"}
    for (agent, role), verdict in reviews.items():
        keys.setdefault(role, f"{kind}|{agent}|{role}|{verdict}")
    return keys


def pattern_keys(kind: str, decision: str, reviews: dict[tuple[str, str], str],
                 extra: Iterable[str] = ()) -> dict[str, str]:
    """level -> key, from the finest to all decisions."""
    pairs = sorted({f"{role}:{v}" for (_, role), v in reviews.items()} | set(extra))
    challenged = any(v == "CHALLENGE" for v in reviews.values())
    return {"pattern": f"{kind}|{decision}|{','.join(pairs)}",
            "challenged": f"{kind}|{'challenged' if challenged else 'unchallenged'}",
            "kind": kind, "all": "all"}


# ---- the table -------------------------------------------------------------------------------

def fit(labelled: Iterable[dict]) -> dict[str, Any]:
    """`labelled`: dicts with `judgments` (role -> key), `patterns` (level -> key) and `right`."""
    judgments: dict[str, list[int]] = {}
    patterns: dict[str, dict[str, list[int]]] = {level: {} for level in LEVELS}
    n = 0
    for d in labelled:
        n += 1
        for key in d["judgments"].values():
            cell = judgments.setdefault(key, [0, 0])
            cell[0] += int(d["right"])
            cell[1] += 1
        for level, key in d["patterns"].items():
            cell = patterns[level].setdefault(key, [0, 0])
            cell[0] += int(d["right"])
            cell[1] += 1
    return {"format": FORMAT, "decisions": n, "min_count": MIN_COUNT,
            "judgments": judgments, "patterns": patterns}


def smoothed(right: int, n: int) -> float:
    return (right + 1) / (n + 2)


def wilson(right: int, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 1.0]
    p = right / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, centre - half), 3), round(min(1.0, centre + half), 3)]


def judged(table: dict, key: str) -> dict[str, Any] | None:
    cell = table["judgments"].get(key)
    if not cell:
        return None
    right, n = cell
    return {"confidence": round(smoothed(right, n), 3), "interval": wilson(right, n),
            "decisions": n}


def combined(table: dict, patterns: dict[str, str]) -> dict[str, Any] | None:
    """The first level with at least `min_count` labelled decisions in the cell."""
    least = table.get("min_count", MIN_COUNT)
    for level in LEVELS:
        cell = table["patterns"].get(level, {}).get(patterns.get(level, ""))
        if cell and (cell[1] >= least or level == "all"):
            right, n = cell
            return {"confidence": round(smoothed(right, n), 3), "interval": wilson(right, n),
                    "decisions": n, "level": level}
    return None


@lru_cache(maxsize=4)
def load(path: str) -> dict[str, Any]:
    table = json.loads(Path(path).read_text())
    if table.get("format") != FORMAT:
        raise ValueError(f"{path} is not a {FORMAT} table")
    return dict(table)


# ---- the assessment of one record --------------------------------------------------------------

def _messages(ids: set[str]) -> dict[str, dict]:
    from ma_pmo.core.protocol import message_dict
    from ma_pmo.db.models import AgentMessageRow
    from ma_pmo.db.session import get_session

    if not ids:
        return {}
    with get_session() as s:
        rows = s.scalars(select(AgentMessageRow).where(AgentMessageRow.message_id.in_(ids)))
        return {r.message_id: {**message_dict(r), "evidence": r.evidence or []} for r in rows}


def _resolves(ev: dict, known: set[str]) -> bool | None:
    """Whether cited evidence exists: a message in the log, a stored lesson. Tracker fields and
    steps are not looked up here (None)."""
    kind = ev.get("kind")
    if kind == "message":
        return ev.get("ref") in known
    if kind == "knowledge":
        from ma_pmo.db.models import KnowledgeDoc
        from ma_pmo.db.session import get_session

        with get_session() as s:
            return s.scalar(select(KnowledgeDoc.id).where(
                KnowledgeDoc.id == ev.get("ref"))) is not None
    return None


def _evidence(record: dict[str, Any], msgs: dict[str, dict]) -> list[dict[str, Any]]:
    """Every item the decision and its reviews cite, each with whether it was found."""
    known = set(msgs)
    cited = [{"by": "decision", **ev} for ev in record["drivers"]]
    for c in record["consulted"]:
        for ev in (msgs.get(c.get("message_id") or "") or {}).get("evidence", []):
            cited.append({"by": c["who"], **ev})
    refs = {ev.get("ref") for ev in cited if ev.get("kind") == "message"}
    found = {**msgs, **_messages({r for r in refs if r} - known)}
    known = set(found)

    def whose(ev: dict) -> dict:  # say whose message a reference is, as the approval card does
        msg = found.get(ev.get("ref") or "") if ev.get("kind") == "message" else None
        return {"agent": msg.get("sender"), "schema": msg.get("schema")} if msg else {}
    return [{**ev, **whose(ev), "resolves": _resolves(ev, known)} for ev in cited]


def _challenged(record: dict[str, Any]) -> list[str]:
    return sorted({c["constraint"] for c in record["consulted"]
                   if c.get("verdict") == "CHALLENGE" and c.get("constraint")})


def assess(record: dict[str, Any], tab: dict[str, Any]) -> dict[str, Any]:
    """The assessment of a decision record (`core.decisions.get`) against a fitted table."""
    kind = record["kind"]
    proposer = next((d["who"] for d in record["decision_makers"] if d.get("role") == "proposer"),
                    None)
    reviews = verdicts(record["consulted"])
    review_ids = {c["message_id"] for c in record["consulted"] if c.get("message_id")}
    msgs = _messages(review_ids | ({record["message_id"]} if record["message_id"] else set()))
    payload = (msgs.get(record["message_id"] or "") or {}).get("payload")
    decision = proposed(kind, payload)
    keys = judgment_keys(kind, proposer, decision, reviews) if proposer else {}

    judgments = []
    if proposer:
        stated = (msgs.get(record["message_id"]) or {}).get("confidence")
        judgments.append({"agent": proposer, "role": "proposer", "verdict": decision,
                          "stated_confidence": stated,
                          "calibrated": judged(tab, keys["proposer"])})
    by_agent: dict[tuple[str, str], list[dict]] = {}
    for c in record["consulted"]:
        if c.get("verdict") in ("CHALLENGE", "VERIFIED", "ALTERNATIVE"):
            by_agent.setdefault((c["who"], c["role"]), []).append(c)
    for (agent, role), items in by_agent.items():
        verdict = reviews.get((agent, role))
        stated = next(((msgs.get(c.get("message_id") or "") or {}).get("confidence")
                       for c in items if c.get("message_id") in msgs), None)
        judgments.append({
            "agent": agent, "role": role, "verdict": verdict, "stated_confidence": stated,
            "constraints": [{"constraint": c.get("constraint"), "verdict": c["verdict"]}
                            for c in items if c["verdict"] != "ALTERNATIVE"],
            "alternatives": [c.get("constraint") for c in items if c["verdict"] == "ALTERNATIVE"],
            "calibrated": judged(tab, f"{kind}|{agent}|{role}|{verdict}") if verdict else None})

    evidence = _evidence(record, msgs)
    challenged = _challenged(record)
    out: dict[str, Any] = {
        "decision": {k: record[k] for k in ("id", "kind", "subject", "title", "status")},
        "judgments": judgments, "evidence": evidence,
        "conflict": {"any": bool(challenged), "constraints": challenged},
    }
    if proposer is None:
        return out | {"combined": None, "reason": "no_agent_proposer"}
    patterns = pattern_keys(kind, decision, reviews)
    if kind not in tab["patterns"].get("kind", {}):
        return out | {"combined": None, "reason": "kind_not_calibrated"}
    return out | {"combined": combined(tab, patterns),
                  "calibrated_on": {"decisions": tab["decisions"], "source": "review cases"}}


# ---- the panel (roadmap 14, step 3) ------------------------------------------------------------

NOT_CHECKED = "not checked: "
NO_CONFIDENCE = {"reason": "not_adopted", "see": "docs/ASSESS-EVAL.md"}


def _alternative(msg: dict | None) -> dict[str, Any] | None:
    data = ((msg or {}).get("payload") or {}).get("data") or {}
    alt = data.get("alternative")
    return dict(alt) if isinstance(alt, dict) else None


def panel(record: dict[str, Any]) -> dict[str, Any]:
    """What is known about one decision, on one panel: who judged it and how, what it rests on
    and whether that was found, the conflict, the alternatives with their risk, what nobody
    checked, and who decided. No confidence of its own (docs/PANEL-EVAL.md). Reads only."""
    ids = {c["message_id"] for c in record["consulted"] if c.get("message_id")}
    if record["message_id"]:
        ids.add(record["message_id"])
    msgs = _messages(ids)
    payload = (msgs.get(record["message_id"] or "") or {}).get("payload")
    judgments: list[dict[str, Any]] = [
        {"agent": d["who"], "role": "proposer", "verdict": proposed(record["kind"], payload)}
        for d in record["decision_makers"] if d.get("role") == "proposer"]
    by_agent: dict[tuple[str, str], list[dict]] = {}
    alternatives = []
    for c in record["consulted"]:
        if c.get("verdict") == "ALTERNATIVE":
            alt = _alternative(msgs.get(c.get("message_id") or ""))
            alternatives.append({"agent": c["who"], "constraint": c.get("constraint"),
                                 "kind": (alt or {}).get("kind"),
                                 "summary": (alt or {}).get("summary"),
                                 "risk": (alt or {}).get("risk")})
        elif c.get("verdict") in ("CHALLENGE", "VERIFIED"):
            by_agent.setdefault((c["who"], c["role"]), []).append(c)
    reviews = verdicts(record["consulted"])
    for (agent, role), items in by_agent.items():
        judgments.append({"agent": agent, "role": role, "verdict": reviews[(agent, role)],
                          "constraints": [{"constraint": c.get("constraint"),
                                           "verdict": c["verdict"]} for c in items]})
    evidence = _evidence(record, msgs)
    challenged = _challenged(record)
    return {
        "decision": {k: record[k] for k in ("id", "kind", "subject", "title", "status")},
        "judgments": judgments,
        "evidence": evidence,
        "evidence_found": {"found": sum(e["resolves"] is True for e in evidence),
                           "missing": sum(e["resolves"] is False for e in evidence),
                           "not_looked_up": sum(e["resolves"] is None for e in evidence)},
        "conflict": {"any": bool(challenged), "constraints": challenged},
        "alternatives": alternatives,
        "not_checked": [c[len(NOT_CHECKED):] for c in record["consequences"]
                        if c.startswith(NOT_CHECKED)],
        "people": [{**d, "chosen": record["outcome"].get("chosen"),
                    "justification": record["outcome"].get("justification")}
                   for d in record["decision_makers"] if d.get("role") != "proposer"],
        "no_confidence": NO_CONFIDENCE,
    }
