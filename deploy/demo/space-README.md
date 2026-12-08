---
title: MA-PMO demo
emoji: 🤝
colorFrom: indigo
colorTo: green
sdk: docker
app_port: 7860
pinned: true
license: agpl-3.0
short_description: Read-only demo of the MA-PMO multi-agent PMO dashboard
---

# MA-PMO: read-only demo

The dashboard of [MA-PMO](https://github.com/ma-pmo/ma-pmo-ext), an open-source multi-agent
PMO, on a fictional demo portfolio. Look around: projects, RAID log, resource load, approvals,
the decision log, KPIs and evaluation, in English or Korean.

It is **read-only**: running agents, approving decisions and changing settings are turned
off here. Install MA-PMO to do those (`pip install ma-pmo`, or `docker compose up`; no API key
needed). No LLM runs in this demo; the agents use their offline fallbacks.

The first visit after a quiet spell can take a minute while the Space wakes up. Every restart
brings the demo data back to where it began.

Built from [deploy/demo](https://github.com/ma-pmo/ma-pmo-ext/tree/main/deploy/demo).
License: AGPL-3.0-or-later.
