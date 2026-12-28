# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""What the public demo needs beyond `python -m ma_pmo.db.init`: run once at every start.

- A3 plans the demo portfolio, so the resource heatmap (/resources) has allocations. It is
  deterministic (no LLM), and its overload alert waits in the approval queue as usual.
- The agents run the weekly status, risk, briefing and stage gate workflows, so Today has decisions
  with what each agent found and where they disagree, and Records has runs, decisions and reports
  (a weekly status in each language).
- `docs/capture_seed.py`, the seed of the README screenshots, adds roles, a commitment past its
  date, an open question, tolerances and RAID items, and an operations portfolio that books R-03
  (the data engineer) for three weeks, so the heatmap goes past 100% there.

No LLM runs, so no cost is shown: the agents use their rules and calibrated tables. The Dockerfile
sets MA_PMO_REPORT_AS_OF to the demo's own calendar; on today's date every project would be late.
"""
from __future__ import annotations

from capture_seed import governance, other_portfolio

from ma_pmo.agents.resource import ResourceAgent
from ma_pmo.core.i18n import use_lang
from ma_pmo.core.scenarios import run_scenario

SCOPE = "PORTFOLIO#2026-Q1"


def main() -> None:
    ResourceAgent().run({"task_ref": SCOPE})
    for scenario in ("risk_escalation", "executive_briefing", "stage_gate_review"):
        run_scenario(scenario)
    governance()
    for lang in ("ja", "zh", "ko", "en"):
        with use_lang(lang):
            run_scenario("weekly_status")
    other_portfolio()


if __name__ == "__main__":
    main()
