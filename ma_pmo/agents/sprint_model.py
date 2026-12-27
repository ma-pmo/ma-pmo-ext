# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Sprint delivery forecast from a learned model (roadmap 13, step 3, docs/SPRINT-EVAL.md).

`MA_PMO_SPRINT_MODEL` points at a file written by `ma-pmo benchmark fit-sprint`: a random forest
on the features of `sprint_features.py`, stored as plain JSON like A4's (`risk_model.py`), so
loading it needs neither pickle nor scikit-learn. The evaluation passed every criterion at 0, 25,
50 and 75% of a sprint. Nothing acts on the forecast: it is shown to people, and changes no
decision, alert or approval.

For the active sprint, `forecast` gives each open task's chance of being done when the sprint
closes, how often test tasks scored like it were done (`meta.reliability`), and the three
features that moved its score most (Saabas's decomposition, as for A4). The expected done count
is the tasks already done plus the sum of the open tasks' chances. Its interval comes from the
test sprints: the 2.5% and 97.5% quantiles of actual minus expected done share, at the measured
point nearest to how far the sprint has run (`meta.sprint_errors`).
"""
from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from ma_pmo.agents.risk_model import contributions, measured, probability
from ma_pmo.agents.sprint_features import NAMES, task_features

FORMAT = "ma-pmo-sprint-forest/1"


@lru_cache
def load(path: str) -> dict[str, Any]:
    model = json.loads(Path(path).read_text(encoding="utf-8"))
    if model.get("format") != FORMAT or list(model.get("features", [])) != list(NAMES):
        raise ValueError(f"not a sprint model file for these features ({FORMAT}): {path}")
    return model


def configured() -> str | None:
    from ma_pmo.core.config import get_settings

    return get_settings().sprint_model or None


def _interval(model: dict[str, Any], elapsed: float) -> dict[str, Any] | None:
    errors = model.get("meta", {}).get("sprint_errors") or {}
    if not errors:
        return None
    nearest = min(errors, key=lambda f: abs(float(f) - min(max(elapsed, 0.0), 0.75)))
    return {"at": float(nearest), **errors[nearest]}


def forecast(sprint: dict[str, Any], now: datetime, model: dict[str, Any], top: int = 3
             ) -> dict[str, Any] | None:
    """What the project page shows for the sprint; None when it has no open task."""
    feats = task_features(sprint, now)
    if not feats:
        return None
    tasks = sprint.get("tasks") or []
    done = sum(float(t.get("percent_complete", 0)) >= 100 for t in tasks)
    rows: list[dict[str, Any]] = []
    for tid, f in feats.items():
        p = probability(model, f)
        _, contrib = contributions(model, f)
        ranked = sorted(contrib, key=lambda k: abs(contrib[k]), reverse=True)[:top]
        rows.append({"task_id": tid, "probability": round(p, 2), "measured": measured(model, p),
                     "reasons": [{"feature": k, "effect": round(contrib[k], 3),
                                  "value": round(f[k], 1)} for k in ranked]})
    rows.sort(key=lambda r: r["probability"])
    n_open = len(rows)
    share = sum(r["probability"] for r in rows) / n_open
    elapsed = next(iter(feats.values()))["elapsed_share"]
    expected = done + share * n_open
    band = _interval(model, elapsed)
    interval = None
    if band:
        interval = [round(done + min(max(share + band["q025"], 0.0), 1.0) * n_open, 1),
                    round(done + min(max(share + band["q975"], 0.0), 1.0) * n_open, 1)]
    meta = sprint.get("sprint") or {}
    return {"sprint": {k: meta.get(k) for k in ("id", "name", "start", "end")},
            "elapsed_share": round(elapsed, 2), "total": len(tasks), "done": done,
            "open": n_open, "expected_done": round(expected, 1), "interval": interval,
            "interval_from": band, "tasks": rows}
