# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""What the public demo needs beyond `python -m ma_pmo.db.init`: run once at every start.

- A3 plans the demo portfolio, so the resource heatmap (/resources) has allocations. It is
  deterministic (no LLM), and its overload alert waits in the approval queue as usual.
- An operations portfolio books R-03 (the data engineer) for three weeks, so the heatmap also
  shows other portfolios' bookings and those weeks go past 100% (as `docs/capture_seed.py`).
- A4 rates the projects' risks, so the overview, projects and RAID pages show a chance of
  slipping with its interval and reasons. With no LLM it uses its rules and calibrated table.
"""
from __future__ import annotations

from ma_pmo.agents.resource import ResourceAgent
from ma_pmo.agents.risk import RiskAgent
from ma_pmo.db.models import Allocation, Portfolio, Project
from ma_pmo.db.session import get_session

SCOPE = "PORTFOLIO#2026-Q1"


def other_portfolio() -> None:
    with get_session() as s:
        s.merge(Portfolio(id="PORTFOLIO#OPS", name="Operations support", period="2026-Q1",
                          plan_start="2026-W03"))
        s.merge(Project(id="OPS-7", portfolio_id="PORTFOLIO#OPS", skill="data",
                        status="green"))
        s.flush()
        for week in ("2026-W05", "2026-W06", "2026-W07"):
            s.add(Allocation(project_id="OPS-7", resource_id="R-03", week=week, hours=12.0))


def main() -> None:
    ResourceAgent().run({"task_ref": SCOPE})
    RiskAgent().run({"task_ref": SCOPE})
    other_portfolio()


if __name__ == "__main__":
    main()
