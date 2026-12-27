# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Usage and cost per workspace and month, from the cost ledger (roadmap 18 step 3).

For an organisation running several teams: what each workspace ran and spent, month by month,
to share the bill or spot a team that needs a budget. Spend outside real runs (dry runs,
replays: `LlmCall.purpose`) is counted apart.
"""
from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select

from ma_pmo.core import workspace
from ma_pmo.db import workspaces
from ma_pmo.db.models import LlmCall, Run
from ma_pmo.db.session import get_session

MAX_MONTHS = 24


def months_back(n: int, now: datetime | None = None) -> list[tuple[str, datetime, datetime]]:
    """The last n calendar months, oldest first: (YYYY-MM, start, end) in UTC."""
    now = (now or datetime.now(UTC)).astimezone(UTC)
    y, m = now.year, now.month
    out = []
    for _ in range(n):
        start = datetime(y, m, 1, tzinfo=UTC)
        end = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=UTC)
        out.append((f"{y:04d}-{m:02d}", start, end))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out[::-1]


def _month(start: datetime, end: datetime) -> dict[str, Any]:
    in_month = (LlmCall.created_at >= start) & (LlmCall.created_at < end)
    with get_session() as s:
        runs = s.scalar(select(func.count(Run.id)).where(Run.started_at >= start,
                                                         Run.started_at < end)) or 0
        calls, prompt, completion, cost, unpriced = s.execute(select(
            func.count(LlmCall.id), func.sum(LlmCall.prompt_tokens),
            func.sum(LlmCall.completion_tokens), func.sum(LlmCall.usd),
            func.count(LlmCall.id) - func.count(LlmCall.usd)).where(
            in_month, LlmCall.purpose.is_(None))).one()
        outside = s.scalar(select(func.sum(LlmCall.usd)).where(
            in_month, LlmCall.purpose.is_not(None)))
    return {"runs": runs, "calls": calls or 0, "tokens": (prompt or 0) + (completion or 0),
            "usd": round(cost or 0.0, 6), "unpriced": unpriced or 0,
            "usd_outside_runs": round(outside or 0.0, 6)}


def report(months: int = 6, now: datetime | None = None) -> dict[str, Any]:
    """Every workspace's usage for the last `months` months, with totals."""
    months = max(1, min(months, MAX_MONTHS))
    window = months_back(months, now)
    rows = []
    for w in workspaces.list_all():
        with workspace.use(w["id"]):
            per = [{"month": label, **_month(start, end)} for label, start, end in window]
        rows.append({"workspace": w["id"], "name": w["name"], "months": per,
                     "total": {k: round(sum(p[k] for p in per), 6) if k.startswith("usd")
                               else sum(p[k] for p in per)
                               for k in ("runs", "calls", "tokens", "usd", "unpriced",
                                         "usd_outside_runs")}})
    return {"months": [label for label, _, _ in window], "workspaces": rows,
            "total_usd": round(sum(r["total"]["usd"] for r in rows), 6)}


def to_csv(data: dict[str, Any]) -> str:
    """One line per workspace and month, for a spreadsheet or a chargeback."""
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["workspace", "month", "runs", "llm_calls", "tokens", "usd", "unpriced_calls",
                "usd_outside_runs"])
    for row in data["workspaces"]:
        for p in row["months"]:
            w.writerow([row["workspace"], p["month"], p["runs"], p["calls"], p["tokens"],
                        f"{p['usd']:.6f}", p["unpriced"], f"{p['usd_outside_runs']:.6f}"])
    return out.getvalue()
