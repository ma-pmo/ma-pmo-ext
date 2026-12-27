<p align="center">
  <img src="https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/logo.png" alt="MA-PMO logo: seven smiling agents holding hands around a checkmark" width="160">
</p>

<h1 align="center">MA-PMO — Multi-Agent Project Management Office</h1>

<p align="center"><i>Seven little AI agents that run your PMO — and always ask a human before the big decisions.</i></p>

<p align="center"><a href="https://huggingface.co/spaces/ma-pmo/demo"><b>▶ Try the live demo</b></a> · read-only, nothing to install</p>

<p align="center"><b>English</b> | <a href="https://github.com/ma-pmo/ma-pmo-ext/blob/main/README.ko.md">한국어</a> | <a href="https://github.com/ma-pmo/ma-pmo-ext/blob/main/README.zh.md">简体中文</a> | <a href="https://github.com/ma-pmo/ma-pmo-ext/blob/main/README.ja.md">日本語</a></p>

[![CI](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml/badge.svg)](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ma-pmo.svg)](https://pypi.org/project/ma-pmo/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25689774.svg)](https://doi.org/10.5281/zenodo.25689774)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://github.com/ma-pmo/ma-pmo-ext/blob/main/LICENSE)
[![Commercial license available](https://img.shields.io/badge/Commercial_license-available-green.svg)](https://github.com/ma-pmo/ma-pmo-ext/blob/main/COMMERCIAL_LICENSE.md)

An LLM-backed **supervisor–worker multi-agent system** for portfolio and project management. Seven agents (A1–A7) plan schedules, allocate resources, detect risks early, review stage gates, search lessons learned and write executive reports. They talk to each other through versioned, schema-validated messages, and a human approves every high-risk decision.

MA-PMO turns the proof-of-concept simulation of the *MA-PMO* paper into a real, measurable system: every action is instrumented on five efficiency axes so hypotheses **H1–H5** can be tested on real telemetry.

> 🇰🇷 **한국어 요약** — LLM 기반 감독자–작업자 멀티 에이전트(A1~A7)로 PMO 업무(일정·자원·리스크·게이트·지식·보고)를 자동화하는 오픈소스입니다. 대시보드와 생성 결과는 **영어·한국어·중국어(간체)·일본어를 지원**합니다(화면 우측 상단 언어 메뉴). 오픈소스(AGPL-3.0)로 무료 사용 가능하며, **상업적 사용(소스 비공개 SaaS·자사 제품 탑재 등)과 각종 문의는 [mjinttt@gmail.com](mailto:mjinttt@gmail.com)** 으로 연락주세요. 전체 한국어 문서: [README.ko.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/README.ko.md)

![MA-PMO demo: today's decisions, one of them decided, the agents, a four-phase agent scenario, its run on the workflow graph, a report, costs and the language switch](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/demo.gif)

## Highlights

- **Seven cooperating agents** — A1 orchestrator routes goals to A2 Planning (CPM), A3 Resources, A4 Risk, A5 Reporting, A6 Governance and A7 Knowledge (RAG with mandatory citations); A8 Auditor then checks their decisions against each other ([docs/REVIEW.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/REVIEW.md)).
- **Runs offline** — with no API key, every agent falls back to deterministic logic, so the whole pipeline works end to end. Add an Anthropic key or a local **Ollama** model to switch on the LLM path.
- **Structured, auditable communication** — Pydantic `.v1` message schemas instead of free-form chat, stored in an append-only log.
- **Human-in-the-loop** — high-severity risks, failed gates and low-confidence messages wait in an approval queue. A4's confidence is calibrated on real release history, and `HITL_RISK_ALPHA` sets a review threshold that keeps wrongly committed alerts under a chosen share.
- **Decisions checked against each other** — a gate the risk agent contradicts, or a report that leaves out a risk, does not quietly go through: builder and dedicated reviews post per-constraint verdicts with evidence, and a commit gate sends challenged decisions to a person with both sides attached ([evaluation](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/REVIEW-EVAL.md)).
- **A record of every decision** — gate and commit-gate decisions, approvals, workflow publishing, budgets and policy changes each leave a MADR-style record: evidence, options, outcome, who decided and who was consulted, and every notification attempt saying who was told. Export one as W3C PROV-JSON, or browse them on the Decision log page ([docs/REVIEW.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/REVIEW.md#decision-records), [evaluation](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/RECORDS-EVAL.md)).
- **Obligations that are followed up** — conditions on a gate or an approval become commitments with a debtor and a due date; missed ones go to the debtor, then the Accountable person, then back to the approval queue. Agents missing a fact ask a person instead of guessing. RACI roles say who decides what, and an Inbox holds each person's questions and commitments ([docs/REVIEW.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/REVIEW.md#commitments), [evaluation](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/COMMITMENTS-EVAL.md)).
- **Governance guardrails** — checks at each control point under a versioned policy (off, observe, enforce): tolerances that raise an exception before a breach (PRINCE2 manage by exception), segregation of duties with two approvers above a threshold, an allowlist for what leaves, input checks, a stop switch, and an evidence pack mapped to NIST AI RMF, ISO/IEC 42001 and the EU AI Act. Only guardrails that met criteria set before their evaluation are enforced by default ([docs/GUARDRAILS.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/GUARDRAILS.md), [evaluation](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/GUARDRAILS-EVAL.md)).
- **Reports a PMO can send** — status, executive, exception, gate and closure reports; figures computed from the plan (time-based SPI, forecast finish, tolerances), what changed since the last report, and an LLM narrative checked against the figures. Read and download them (HTML, Markdown, CSV, JSON, PDF by printing) on the Reports page, the API or `ma-pmo report` ([docs/REPORTS.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/REPORTS.md)).
- **Measurable** — five-axis KPIs (time, resource, delivery, risk, cost), 20 lifecycle scenarios, an experiment harness that exports paper-ready Markdown, and a benchmark that replays 2,367 public Jira releases as they stood two weeks before shipping, with baselines and leak-tested features ([docs/BENCHMARK.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/BENCHMARK.md)).
- **Four languages** — dashboard, API responses, reports and LLM output in English, Korean, Simplified Chinese or Japanese (`?lang=ko`, `Accept-Language`, or `MA_PMO_LANG`). The Chinese and Japanese texts have not been reviewed by a native speaker yet; corrections are welcome.
- **Pluggable integrations** — Slack and webhook notifications; Jira Cloud, GitHub or Linear as the data source; .ics resource calendars; and a plugin entry point for your own.
- **Evaluate on your own data** — fill-in data templates with line-by-line validation, H1–H5 reports with verdicts (Markdown/HTML), and an experiment scaffold (`ma-pmo harness new`).
- **MCP server** — `ma-pmo mcp` gives AI assistants nine tools over the Model Context Protocol; approvals stay human.
- **Learn harness engineering** — a [hands-on course](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/learn/README.md): eight lectures and six labs with automatic checks (`ma-pmo learn`).
- **Workspaces** — teams or clients kept apart down to the database (Postgres row-level security), roles per workspace, a workspace and portfolio switcher in the dashboard, sign-in at your identity provider (OIDC) with groups mapped to roles, and an Organisation screen for members, budgets, policy, monthly usage and audit-record retention across workspaces ([docs/AUTH.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/AUTH.md#oidc-sign-in)).
- **Workflows you can see and change** — each workflow drawn as parallel stages with a live run overlay; an editor checked as you type, a dry run on demo data, and versions: a draft runs only after an approver publishes it.
- **LLM cost control** — a ledger of every call priced from a versioned table, monthly and per-run budgets that fall back to deterministic logic instead of failing, a fast model per step, and replay-based recommendations (95% intervals) that a person approves.
- **A dashboard for PMO work** — five screens: Today, Projects, Agents, Records and Settings. Today groups approval requests about the same problem, so 113 requests in the demo become 2 decisions, each with what the agents found, where they disagree and one place to answer ([docs/OVERVIEW.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/OVERVIEW.md)). Projects shows schedule, risks and people, and what a late task would do to the finish. Behind them are the RAID log, a load heatmap, health scores by a fixed rule with every part shown, and a view for each role. Light/dark themes and a mobile layout.

## Screenshots

| Today: requests grouped into decisions | One decision: findings, disagreement, answer |
|---|---|
| ![Today: two decisions waiting, each a project with its question in plain words and the agents for and against, and what other people owe with a remind button](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/today-en.png) | ![A case: what the schedule, staffing and risk agents found, the agents for and against the gate, and the decision box](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/case-en.png) |
| **Agents: who said what last, and giving them a job** | **Projects: schedule, risks and people** |
| ![Agents: the eight agents with their role and latest result, a job to run with the agents it uses, and the stop switch](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/agents-en.png) | ![Projects: the list with each project's health, and PROJ-31's schedule with milestones, tasks and a what-if](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/project-en.png) |
| **Health scores: what needs you, and why** | **KPI & agents** |
| ![Overview: project counts by health, what needs attention (late projects, high risks, approvals waiting, missed commitments), and each project's health score with its parts](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/overview-en.png) | ![KPI and agent console with five-axis KPIs, insights and charts](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/dashboard-en.png) |
| **RAID log: found and written items, with actions** | **Resource load: each person's week against capacity** |
| ![RAID log: risks, assumptions, issues and dependencies; items found by the agents and written by people, an action assigned to a blocked task](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/raid-en.png) | ![Resource heatmap: three people over twelve weeks; R-03 is at 138% for three weeks because another portfolio booked hours after A3 planned](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/resources-en.png) |
| **The executive's first screen** | **The project manager's first screen** |
| ![Executive view: decisions waiting, projects forecast past their deadline, AI cost against the monthly budget](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/overview-executive-en.png) | ![Project manager view: PROJ-31's health, milestones with the forecast past the deadline, its open RAID items and actions](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/overview-pm-en.png) |
| **Agent collaboration trace** | |
| ![Four-phase scenario trace](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/scenario-trace-en.png) | |
| **Evaluation (verdicts, calibration, search quality)** | **Human-in-the-loop approvals** |
| ![Evaluation page with hypothesis verdicts, confidence calibration and A7 search quality](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/evaluation-en.png) | ![Approval queue for high-risk decisions](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/approvals-en.png) |
| **20 lifecycle scenarios** | **Integrations and platform status** |
| ![Scenario catalog with category tabs](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/scenarios-en.png) | ![Integrations and platform status (auth, tracing, search, calendars, MCP)](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/integrations-en.png) |
| **Workflow with a run on it, and its versions** | **Workflow editor (checked as you type)** |
| ![Workflow graph coloured by a finished run, step table and versions with a draft to publish](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/workflows-en.png) | ![Workflow editor with steps, model tiers, locked required step and live graph](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/workflow-editor-en.png) |
| **Costs and budgets** | **Model recommendations from replays** |
| ![Costs page with spend, calls, tokens and monthly and per-run budgets](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/costs-en.png) | ![Replay results comparing the standard and fast model with 95% intervals, approve or reject](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/recommendations-en.png) |
| **A challenged decision waiting for a person** | **The run's board: reads, verdicts, commits** |
| ![Approval queue with a gate held for review: challenges from the builder and the dedicated reviewer, citing A4's risk alert](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/review-en.png) | ![Run board with each step's read mode, posts and verdicts, and decisions committed or held](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/run-board-en.png) |
| **Reports: what changed, figures, downloads** | **Decision log** |
| ![Reports page: list of status and executive reports, the selected weekly status report with what changed since the last one, and download buttons](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/reports-en.png) | ![Decision log: decisions by kind and status, one record with its evidence, options, people consulted, notifications and a PROV-JSON download](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/decisions-en.png) |
| **Inbox: agents' questions and commitments** | **Roles (RACI)** |
| ![Inbox with an agent's question to answer by date and commitments, one overdue and escalated](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/inbox-en.png) | ![Role map: who is Responsible, Accountable, Consulted and Informed per decision kind and project](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/roles-en.png) |
| **Policy: stop switch, guardrail modes, tolerances** | **Guardrail log: what the guardrails found** |
| ![Policy page with the stop switch, each guardrail's mode and the workspace tolerances](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/policy-en.png) | ![Guardrail log filtered to findings: tolerance exceptions, an injected instruction and masked personal data seen in observe mode](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/guardrails-en.png) |
| **Organisation: every workspace, its members, where roles come from** | |
| ![Organisation page: each workspace with members, admins, this month's spend against the limit, policy version and state; the members of one workspace; and where roles come from](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/org-en.png) | |

Korean UI: [today](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/today-ko.png) · [one decision](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/case-ko.png) · [agents](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/agents-ko.png) · [overview](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/overview-ko.png) · [project](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/project-ko.png) · [RAID log](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/raid-ko.png) · [resource load](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/resources-ko.png) · [executive view](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/overview-executive-ko.png) · [project manager view](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/overview-pm-ko.png) · [KPI & agents](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/dashboard-ko.png) · [scenario trace](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/scenario-trace-ko.png) · [evaluation](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/evaluation-ko.png) · [approvals](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/approvals-ko.png) · [scenarios](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/scenarios-ko.png) · [integrations](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/integrations-ko.png) · [workflows](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/workflows-ko.png) · [workflow editor](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/workflow-editor-ko.png) · [costs](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/costs-ko.png) · [recommendations](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/recommendations-ko.png) · [review](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/review-ko.png) · [run board](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/run-board-ko.png) · [reports](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/reports-ko.png) · [decision log](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/decisions-ko.png) · [inbox](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/inbox-ko.png) · [roles](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/roles-ko.png) · [organisation](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/org-ko.png) · [policy](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/policy-ko.png) · [guardrail log](https://raw.githubusercontent.com/ma-pmo/ma-pmo-ext/main/docs/assets/guardrails-ko.png). The spend on the Costs screenshots, the report history, roles, commitments and guardrail results are sample data from [docs/capture_seed.py](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/capture_seed.py). Light and dark themes follow the OS setting.

## Quick start

### Install from PyPI (API + agents + CLI)

```bash
pip install ma-pmo
ma-pmo init-db                 # create the SQLite schema and load the demo portfolio
ma-pmo serve                   # API on http://127.0.0.1:8000 (Swagger UI at /docs)
ma-pmo eval                    # H1–H5 evaluation summary (no API key needed)
```

From 1.0, upgrades within a major version keep the API, commands and configuration ([docs/STABILITY.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/STABILITY.md)).

### Run from source (includes the Next.js dashboard)

```bash
git clone https://github.com/ma-pmo/ma-pmo-ext.git && cd ma-pmo-ext
make dev          # install dependencies + create .env
make db-init      # SQLite schema + fixtures
make test         # test suite
make api          # FastAPI on http://localhost:8000/docs
make web          # dashboard on http://localhost:3000
```

**LLM options** (all optional — without them the deterministic fallbacks run):

| Mode | Setup |
|---|---|
| Offline | nothing to configure |
| Local Ollama (free) | `ollama pull llama3.1:8b` then `make api-ollama` |
| Anthropic Claude | set `ANTHROPIC_API_KEY` in `.env`, then `make api` |

Or with Docker, from the images published with each release (offline, nothing to configure):

```bash
docker compose up   # from a clone; or without one:
docker run -d -p 8000:8000 -v ma-pmo-data:/app/data ghcr.io/ma-pmo/ma-pmo-api:latest
docker run -d -p 3000:3000 -e MA_PMO_API_BASE=http://localhost:8000 ghcr.io/ma-pmo/ma-pmo-web:latest
```

Docker Compose and Kubernetes manifests are described in [deploy/README.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/deploy/README.md).

### Integrations (Slack, webhooks, Jira, GitHub, Linear)

Turn them on with environment variables; failures never stop the agents.

```bash
MA_PMO_INTEGRATIONS=slack,jira       # trackers: jira | github | linear (one at a time)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
JIRA_BASE_URL=https://your-team.atlassian.net  JIRA_EMAIL=...  JIRA_API_TOKEN=...  JIRA_PROJECT_KEYS=PAY,DATA
MA_PMO_CALENDAR_DIR=./calendars     # <resource_id>.ics per person: A3 allocates around meetings and leave
MA_PMO_RETRIEVER=vector             # A7 vector search (offline, or MA_PMO_EMBEDDING_MODEL=...)
```

`GET /integrations` shows what is active; `POST /integrations/slack/test` sends a test message. Setup, event list and how to write your own plugin: [docs/INTEGRATIONS.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/INTEGRATIONS.md).

### Add your own agent (plugins)

A worker agent can live in its own package: declare an `AgentSpec`, register it under the `ma_pmo.agents` entry point, and the orchestrator routes to it, with the same audit log and approval gate as built-in agents. `ma-pmo agents` lists what is installed. Guide: [docs/PLUGINS.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/PLUGINS.md), example: [examples/agent-plugin](https://github.com/ma-pmo/ma-pmo-ext/tree/main/examples/agent-plugin).

### MCP server (AI assistants)

```bash
pip install "ma-pmo[mcp]"
claude mcp add ma-pmo -- ma-pmo mcp      # or any MCP client: command `ma-pmo mcp`
```

Eight tools — portfolio status, CPM schedule, risks, pending approvals, scenarios, H1–H5 verdicts, lessons learned. Approving stays a human action. Setup: [docs/MCP.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/MCP.md).

### Tracing agent runs (OpenTelemetry)

`pip install "ma-pmo[otel]"`, then `OTEL_ENABLED=true` (plus `OTEL_EXPORTER_OTLP_ENDPOINT` for Jaeger, Tempo or a collector). Each scenario run becomes one trace — workflow → agents → LLM calls — with fallbacks marked. Local Jaeger setup: [infra/otel](https://github.com/ma-pmo/ma-pmo-ext/blob/main/infra/otel/README.md).

### Authentication

The API starts with authentication **off** for local use. Before others can reach it, turn on API keys with roles (`viewer`, `operator`, `approver`, `admin`) — the approver recorded on a decision is then the authenticated user:

```bash
MA_PMO_AUTH_MODE=api_key
MA_PMO_API_KEYS=alice:approver:$(openssl rand -hex 24),ci-bot:operator:$(openssl rand -hex 24)
```

For sign-in at your identity provider set `MA_PMO_AUTH_MODE=oidc`; a proxy header or anything else plugs in as a custom authenticator: [docs/AUTH.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/AUTH.md). Running one installation for several teams or clients (workspaces, roles, budgets, usage, retention, and which license fits) is covered in [docs/MULTI-TEAM.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/MULTI-TEAM.md).

### Language

| Where | How |
|---|---|
| Dashboard | language menu at the top right (remembered), or `?lang=ko` (`zh`, `ja`) in the URL |
| API | `?lang=ko` (`zh`, `ja`) query parameter or `Accept-Language` header |
| Default for CLI, reports and LLM output | `MA_PMO_LANG=en` (default), `ko`, `zh` or `ja` |

Agents write in the language of the request, and what they wrote is stored in it: switching later does not translate earlier records. Course labs (`ma-pmo learn`) and paper experiments are in English and Korean only, and show English in the other two.

### End-to-end demo

```bash
curl -X POST localhost:8000/orchestrate \
  -H 'content-type: application/json' \
  -d '{"goal": "Generate Q1 portfolio executive report"}'
# → A1 routes to A5 → status roll-up → report (LLM or fallback) → report.v1 validation → RCT KPI

curl 'localhost:8000/kpi?axis=time'      # report cycle time (RCT)
curl localhost:8000/approvals             # HITL pending queue

# A4 Risk: event-driven early detection
curl -X POST localhost:8000/webhooks/issue \
  -H 'content-type: application/json' \
  -d '{"project_id": "PROJ-31", "event_type": "issue_updated"}'
curl 'localhost:8000/risks?lang=ko'       # risk register, in Korean

# A2 Planning · A3 Resources · A6 Governance · A7 Knowledge (deterministic)
curl -X POST localhost:8000/plan
curl -X POST localhost:8000/allocate
curl -X POST 'localhost:8000/gate-review?gate=G2-planning'
curl -G localhost:8000/knowledge/search --data-urlencode 'q=data migration delay risk'

# Scenarios (plan → execute → complete → insight) with paper-ready Markdown
curl -X POST 'localhost:8000/scenarios/quarterly_review/run?format=markdown'
curl localhost:8000/eval                  # H1–H5 as JSON
```

### Evaluate on your own data (templates)

```bash
ma-pmo template data ./my-org            # fill-in CSV/JSON files + guide (English/Korean)
ma-pmo template validate ./my-org        # line-by-line checks: dates, numbers, ids, cycles
ma-pmo eval --data ./my-org              # H1–H5 on your data, in an isolated DB inside the folder
ma-pmo template report --data ./my-org --format html --out report.html   # report with verdicts
ma-pmo harness new risk_focus --hypothesis H3 --repeat 3                  # scaffold an experiment
```

The same is available over HTTP: `GET /templates/data.zip`, `POST /templates/validate` (zip body), `GET /eval/report?format=md|html`.

### Learn harness engineering (course)

Eight lectures on building dependable multi-agent systems, taught on this codebase, plus six labs (notifier, dataset repair, ablation, tracker, MCP tool, gate calibration) with starter files, reference solutions and automatic checks. Offline, no API key.

```bash
ma-pmo learn list          # the six labs
ma-pmo learn start 1       # copy the starter files to ./learn/lab1
ma-pmo learn check 1       # ✓/✗ per requirement, with hints
```

Start here: [docs/learn/README.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/learn/README.md).

## Architecture

```
Presentation   Next.js dashboard · scenarios · HITL approval UI (four languages)
Orchestration  A1 Orchestrator · workflows run by one LangGraph executor
Workers        A2 Planning · A3 Resources · A4 Risk · A5 Reporting · A6 Governance · A7 Knowledge
Shared state   Blackboard (PortfolioState) · append-only message log
Persistence    SQLite by default, Postgres with ma-pmo[postgres] · migrations · run records · LangGraph checkpoints
Platform       LLM gateway (LiteLLM: Anthropic / Ollama) · local RAG · structured logging
```

| Agent | Role | Needs an LLM? |
|---|---|---|
| A1 Orchestrator | decompose the goal → route to workers → synthesize | optional (keyword routing fallback) |
| A2 Planning | CPM critical path, projected finish, SPI/slippage | no |
| A3 Resources | skill-matching allocation, utilization/idle rate, overload alerts | no |
| A4 Risk | rule-based signals → severity and mitigation → HITL gate | optional (rule-based fallback) |
| A5 Reporting | executive status report (`report.v1`) + RCT | optional (rule-based fallback) |
| A6 Governance | stage gates G1–G4 against a checklist | no |
| A7 Knowledge | lessons-learned retrieval with enforced citations | retrieval no, synthesis optional |

## Hypothesis validation (H1–H5)

| Hypothesis | Measurement | Baseline / ground truth |
|---|---|---|
| H1 Reporting time | RCT before/after (A5) | manual baseline in `ma_pmo/fixtures/baselines.json` |
| H2 Idle rate | resource utilization / idle rate (A3) | target utilization |
| H3 Risk | rule-based detection precision / recall / F1 | labels in `ma_pmo/fixtures/risk_ground_truth.json` |
| H4 Success rate | A7 knowledge ablation (citation coverage) | A7 on / off |
| H5 Moderation | SPI stratified by portfolio complexity | complexity median |
| Calibration | ECE / Brier of agent confidence; HITL threshold what-if | risk labels, approval decisions |

See [docs/PAPER_VALIDATION_GUIDE.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/PAPER_VALIDATION_GUIDE.md) for the full reproduction procedure, and [ma_pmo/harness/README.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/ma_pmo/harness/README.md) for batch experiments and ablations.

### Five-axis KPIs

| Axis | Metric | Instrumentation |
|---|---|---|
| Time | report cycle time (RCT) | request → completion timestamps |
| Resource | utilization / idle rate | allocated vs. available capacity |
| Delivery | SPI, slippage, gate score | CPM + EVM events |
| Risk | lead time (RLT), detections | detected_at vs. expected materialization |
| Cost | tokens, latency, approval delay | LLM gateway usage + HITL |

> Includes the **agent operating cost** (tokens, latency, hand-offs, approval delay) that the original simulation left out.

### Paper ↔ implementation

| Paper | Implementation |
|---|---|
| §3.2 Agent table | `ma_pmo/agents/` |
| §3.3 Message protocol | `ma_pmo/core/schemas/`, `ma_pmo/core/protocol.py` |
| §3.5 Five-axis metrics | `ma_pmo/core/kpi.py`, `kpi_event` table |
| §4 Simulation → real measurement | `ma_pmo/agents/`, `ma_pmo/core/`, `ma_pmo/eval/` |
| Hypotheses H1–H5 | `ma_pmo/eval/`, `ma_pmo/harness/` |
| §8 Governance (HITL) | `ma_pmo/core/hitl.py`, `ma_pmo/core/executor.py` |

## Project layout

```
ma_pmo/            Python package (published to PyPI)
  agents/          A1–A7 and the agent registry
  sdk/             public SDK for agent plugins
  api/             FastAPI app and routers
  core/            schemas, protocol, KPIs, HITL, graph, i18n, scenarios
  connectors/      issue tracker (mock), resource calendars (.ics), knowledge store
  integrations/    Slack, webhook, Jira, GitHub and Linear integrations + plugin registry
  db/              SQLAlchemy models and init
  eval/  harness/  hypothesis evaluation and experiment harness
  learn/           course labs: starters, solutions, automatic checks
  fixtures/        demo portfolio, lessons learned (four languages), baselines
apps/web/          Next.js dashboard (English, Korean, Chinese, Japanese)
deploy/  infra/    Docker, Kubernetes, optional production infra
docs/              paper validation guide, course (docs/learn), evidence, screenshots
tests/             pytest suite
```

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/CONTRIBUTING.md) for setup, tests and the PR process, and follow the [Code of Conduct](https://github.com/ma-pmo/ma-pmo-ext/blob/main/CODE_OF_CONDUCT.md). Report vulnerabilities privately as described in [SECURITY.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/SECURITY.md). Release notes are in [CHANGELOG.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/CHANGELOG.md).

## License

MA-PMO is **dual-licensed**:

| Use case | License | Cost |
|---|---|---|
| Personal, academic, research, evaluation and open-source projects | [GNU AGPL-3.0-or-later](https://github.com/ma-pmo/ma-pmo-ext/blob/main/LICENSE) | Free |
| Commercial / proprietary use where you **cannot or do not want to** meet the AGPL obligations (e.g. closed-source SaaS, embedding in a proprietary product, a hosted service without source disclosure) | [Commercial license](https://github.com/ma-pmo/ma-pmo-ext/blob/main/COMMERCIAL_LICENSE.md) | Contact us |

Under the AGPL you may use, modify and redistribute MA-PMO freely — **including commercially** — as long as you release the complete corresponding source of your modified version under the AGPL, *including* when users interact with it over a network (AGPL §13). If that does not work for your business, a commercial license removes those obligations and can include support, warranty and custom terms.

From 1.0.1, [additional terms](https://github.com/ma-pmo/ma-pmo-ext/blob/main/ADDITIONAL_TERMS.md) under AGPL section 7 apply: when you distribute MA-PMO or a version of it, keep the copyright notices and the author attribution, mark modified versions as changed, and do not present MA-PMO as your own work.

Copyright © 2026 myeongjin.ji. See [NOTICE](https://github.com/ma-pmo/ma-pmo-ext/blob/main/NOTICE).

> This section is a plain-language summary, not legal advice. The [LICENSE](https://github.com/ma-pmo/ma-pmo-ext/blob/main/LICENSE) text governs.

## Trademark

"MA-PMO" and the MA-PMO logo are trademarks of myeongjin.ji. The open-source license covers the code, not the name. You can say a product is "built with MA-PMO" or "a fork of MA-PMO", but using the name for a commercial product or service needs permission. See [TRADEMARKS.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/TRADEMARKS.md).

## Commercial use & contact

📧 **[mjinttt@gmail.com](mailto:mjinttt@gmail.com)**

- **Commercial licensing** — closed-source / SaaS / OEM use, pricing and terms
- **Enterprise support** — deployment, integration (Jira, calendar, vector DB connectors), customization
- **Research collaboration** — paper validation (H1–H5), joint experiments, citation questions
- **General questions** — anything not suited to a public issue

For bugs and feature requests, please use [GitHub Issues](https://github.com/ma-pmo/ma-pmo-ext/issues) so others can benefit. For security vulnerabilities, follow [SECURITY.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/SECURITY.md) and **do not** open a public issue.

## Acknowledgements

The review of agent decisions follows *ArcticSwarm: Deferring Early Consensus in Long-Horizon Multi-Agent Research* (Yoon, Liu, Wang, Wu, Xu, Kuang, Hwang, He and Yao, 2026, [arXiv:2609.01870](https://arxiv.org/abs/2609.01870), CC BY 4.0), implemented independently for project management; no code from its repository is included. See [docs/REVIEW.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/REVIEW.md#acknowledgement).

## Citation

If you use MA-PMO in research, please cite it using [CITATION.cff](https://github.com/ma-pmo/ma-pmo-ext/blob/main/CITATION.cff) (GitHub's "Cite this repository" button), with the version you used:

```bibtex
@software{ma_pmo,
  author  = {Ji, Myeongjin},
  title   = {{MA-PMO: Multi-Agent Project Management Office}},
  year    = {2026},
  version = {1.0.1},
  doi     = {10.5281/zenodo.25689774},
  url     = {https://github.com/ma-pmo/ma-pmo-ext},
  license = {AGPL-3.0-or-later}
}
```

The DOI [10.5281/zenodo.25689774](https://doi.org/10.5281/zenodo.25689774) always leads to the latest version. Each version also has its own DOI, listed on its Zenodo page: use that one to point to exactly what you ran (1.0.1: [10.5281/zenodo.25689775](https://doi.org/10.5281/zenodo.25689775)).
