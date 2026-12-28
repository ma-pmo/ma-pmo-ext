# Changelog

**English | [한국어](#변경-내역-한국어)**

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Security
- Dependencies: litellm 1.101.3, which closes GHSA-237m-2qxv-ww7c (cached answers of the LiteLLM proxy's semantic cache could reach another tenant). MA-PMO calls LiteLLM as a library and does not use that cache. Dashboard: next 16.5.3, react and react-dom 19.3.1, playwright-core 1.66.1 and @types/react 19.3.4 (the last two for development only).

## [1.1.0] - 2026-12-28

A new dashboard, and two more languages. Five screens replace 18 menu entries, requests about the same problem become one decision, and the dashboard, API responses, reports and CLI also come in Simplified Chinese and Japanese. The REST API, commands and configuration of 1.0 keep working; this version adds to them and needs no database change.

### Added
- **DOI** [10.5281/zenodo.25689774](https://doi.org/10.5281/zenodo.25689774) in the README, CITATION.cff and the package links. Releases from 1.0.1 are archived on Zenodo.
- **Today** ([docs/OVERVIEW.md](docs/OVERVIEW.md)): approval requests about the same problem are shown as one decision per project, with what the agents found, where they disagree and one place to answer. `GET /cases` returns the same.
- **`close_repeats` on `POST /approvals/{id}`**: deciding the newest request closes the earlier ones that asked the same question, recorded as `superseded`. Requests with more at stake, or that a paused run waits on, stay open.
- **Remind**: `POST /commitments/{id}/remind` tells the person who owes a commitment through the notifiers (`commitment.reminder`).
- **Simplified Chinese and Japanese** in the dashboard, API responses, reports, CLI and LLM output (`?lang=zh`, `?lang=ja`, `MA_PMO_LANG`), with a language menu at the top right and a README in each. The texts have not been reviewed by a native speaker yet. Course labs, paper experiments and the other documents stay in English and Korean.
- **Lessons search reads Chinese and Japanese**, and the demo lessons are in four languages.
- **Guardrails read Chinese and Japanese**: instructions hidden in a text (`injection_check`), and Chinese identity and mobile numbers and Japanese My Number (`pii_mask`). The new patterns were checked only on sentences written with them, not in a separate evaluation.

### Changed
- **The dashboard has five screens instead of 18 menu entries**: Today, Projects, Agents, Records and Settings, in a bar at the top. Agents are named by what they do. Every page keeps its address, and the previous first page is at `/?view=pmo`.
- **Dropdowns, date fields and confirmations are the dashboard's own**, so they look and work the same in every browser and with the keyboard. Buttons follow one layout on every page: one main action per card, downloads and rare actions in a menu, long lists a page at a time.

### Fixed
- The stop button in the header now follows a stop or restart made on another part of the page.
- The check of LLM report texts now sees figures that touch a Chinese, Japanese or Korean word ("진척20%") and full-width digits. It passed over them before.

## [1.0.1] - 2026-12-27

License terms and citation. The agents, the API and the commands work as in 1.0.0. This is the first version under the additional terms.

### Added
- **Additional terms under AGPL section 7** ([ADDITIONAL_TERMS.md](ADDITIONAL_TERMS.md)): keep the copyright notices and the author attribution, mark modified versions as changed and do not misrepresent the origin, no use of the author's name for publicity, no trademark rights. The license stays AGPL-3.0-or-later or commercial. Versions up to 1.0.0 keep the terms they were published with.
- **License header in every source file**, checked by `tests/test_license_headers.py`.
- **Legal notice in the dashboard and the API docs**, with a link to the source. `MA_PMO_SOURCE_URL` points it to your own repository when you run a modified version (AGPL section 13).
- **Citation**: a BibTeX entry in the README and Zenodo metadata (`.zenodo.json`), so releases can be archived with a DOI.

### Changed
- The package and the API image now carry LICENSE, NOTICE and the additional terms, and the package metadata uses an SPDX license expression.

## [1.0.0] - 2026-12-16

MA-PMO 1.0: a verified decision layer on top of Jira, Linear and GitHub, self-hosted (PyPI, Docker images, Kubernetes manifests) under the AGPL or a commercial license. The code is 1.0.0rc2's. From this release the REST API, commands, configuration, plugin SDK, MCP tools and database upgrades are kept stable within 1.x ([docs/STABILITY.md](docs/STABILITY.md)); running it for several teams is described in [docs/MULTI-TEAM.md](docs/MULTI-TEAM.md). Changes since 0.15.0 are listed under 1.0.0rc1 and 1.0.0rc2 below.

### Changed
- Development status: Production/Stable.

## [1.0.0rc2] - 2026-12-16

Second release candidate. The package is the same as 1.0.0rc1, which reached PyPI; rc1's container images were not published, because the image tags were read as SemVer, which rejects `1.0.0rc1`.

### Fixed
- **Images for pre-releases**: the release workflow reads the tag as PEP 440, the package's own version scheme. A release `vX.Y.Z` still gets the image tags `X.Y.Z`, `X.Y` and `latest`; a pre-release such as `v1.0.0rc2` gets `1.0.0rc2` only.

## [1.0.0rc1] - 2026-12-16

Release candidate for 1.0.0: the same features as 0.15.0, plus the stability promise that 1.0 makes. MA-PMO 1.0 is self-hosted (PyPI, Docker images, Kubernetes manifests) under the AGPL or a commercial license. If nothing found in this candidate needs a change, 1.0.0 is this code with the version changed.

### Added
- **What 1.x keeps stable** ([docs/STABILITY.md](docs/STABILITY.md)): from 1.0.0 the REST API, `ma-pmo` commands (except `benchmark` and `learn`), environment variables, the plugin SDK and its entry point groups, the MCP tools and database upgrades are kept within a major version; what is not covered, how things are deprecated, and which releases get fixes. `tests/test_public_surface.py` checks it against `tests/data/public-surface.json` (103 REST operations, 43 commands, 67 variables, 9 MCP tools) and fails when something recorded there is removed or starts to require a new field. `ma_pmo.cli.build_parser()` returns the command line parser.

### Changed
- **Supported versions** ([SECURITY.md](SECURITY.md)): security fixes go into the latest 1.x minor release.

## [0.15.0] - 2026-12-15

Roadmaps 14, 15, 17 and 18 are done and roadmap 16 has its first measurement. Each decision gets one assessment panel and each alternative its risk; each run gets a verification report, a consistency fingerprint and recovery from a failed step; an organisation can sign people in with OIDC, manage every workspace on one screen, see usage per workspace and set how long audit records are kept. Three results were measured and not adopted, and are kept as evaluations: a combined confidence per decision, a Monte Carlo schedule forecast, and causal effects within a release.

### Added
- **Guide to running MA-PMO for several teams** ([docs/MULTI-TEAM.md](docs/MULTI-TEAM.md), roadmap 18 step 4): one page that puts Postgres with row-level security, OIDC sign-in and role mapping, workspaces and members, budgets and policy per workspace, usage and retention, and evidence packs in the order an organisation sets them up, with which license fits each way of running it (linked from COMMERCIAL_LICENSE.md, the README, AUTH and the deployment guide). The README's authentication section now names the built-in OIDC mode.
- **Usage per workspace and retention of audit records** ([docs/AUTH.md](docs/AUTH.md#usage-and-cost), roadmap 18 step 3): the Organisation screen shows what each workspace ran and spent on LLM calls month by month, with spend from dry runs and replays counted apart and a CSV download (`GET /org/usage`). Each workspace can set how long it keeps its guardrail log, notification log and cost ledger ([Retention](docs/AUTH.md#retention)): nothing is deleted by default, a period is at least 180 days, and decision records, approvals, policy versions and runs are never deleted. Periods are part of the policy (`GET/PUT /retention`); deleting is a separate step (`POST /retention/apply`, a dry run unless `dry_run=false`, or `ma-pmo retention apply --yes`) that leaves a `retention` record with the counts.
- **Organisation screen** ([docs/AUTH.md](docs/AUTH.md#organisation-screen), roadmap 18 step 2): **Admin → Organisation** shows every workspace with its members, admins, this month's spend against the limit, policy version and stop switch, and where roles come from (the OIDC group map or API key names, never keys). Organisation admins create workspaces; they and a workspace's own admins grant and revoke its members. Every change is a `membership` record in the decision log. New API: `GET /org`, `GET/POST /org/workspaces`, `GET/POST/DELETE /org/workspaces/{id}/members`.
- **OIDC sign-in** ([docs/AUTH.md](docs/AUTH.md#oidc-sign-in), roadmap 18 step 1): `MA_PMO_AUTH_MODE=oidc` signs people in to the dashboard at the organisation's identity provider (authorization code with PKCE, no client secret in the dashboard). The API checks the ID token against the issuer's published keys and maps groups to roles with `MA_PMO_OIDC_ROLE_MAP` (`group=role`, or `workspace/role` for one workspace). New: `GET /auth/config`, the `oidc` extra (PyJWT), a sign-in card, sign-out, and a "no access" card. Tested with Keycloak 24 (RS256) and node `oidc-provider` 8 (ES256).
- **Decision assessment evaluation, not adopted** ([docs/ASSESS-EVAL.md](docs/ASSESS-EVAL.md), roadmap 14 step 1): `ma-pmo eval --assessment` calibrates each judgment on a decision (proposer, builder, dedicated reviewer) and combines them through a pattern table, on 70 labelled decisions from the review evaluation's cases, scored leave one case out against criteria committed before the run. Conflicts still reach a person (100%), no control is held, and every committed decision gets evidence and a combined confidence, but the combined confidence's ECE (0.044) is above the proposer's (0.028), which is calibrated while separating nothing. So the assessment does not ship in the API; the code and the evaluation stay, and a second round needs a criterion that rewards discrimination and new labelled decisions.
- **Risk of each alternative** ([docs/ALT-RISK-EVAL.md](docs/ALT-RISK-EVAL.md), roadmap 14 step 2): review alternatives now carry the mean chance that the project's open tasks are not done by the deadline, now and, for a moved deadline, if chosen. It comes from A4's learned scorer fitted with the new `ma-pmo benchmark fit-a4 --offsets` (rows 7 to 42 days before each release, so the deadline matters to it); `ma-pmo benchmark alt-risk` is the evaluation. All six criteria set before the run hold: PR-AUC 0.961 and ECE 0.047 at the current deadline, the score falls as the deadline moves, ROC-AUC 0.83 and ECE at most 0.033 against whether issues were done by the later date, the review evaluation unchanged, and every alternative with a number or a reason. The step is about half what happened (−0.044 against −0.087 at 28 days). Adding capacity and passing on a mitigation get no number, since nothing in the data could check one. Shown only with alternatives and the scorer both on.
- **Decision assessment, round 2, not adopted** ([docs/ASSESS-EVAL.md](docs/ASSESS-EVAL.md)): `ma-pmo eval --assessment --replay DATA` labels each gate and report by what happened to 711 Public Jira test releases (tables fitted on the earliest 70% of releases), against a plan merged before the run. The combined confidence ties the proposer's exactly (Brier 0.1102 both), because on releases the reviewers challenge every passing gate and verify every failing one: their verdicts carry nothing the gate's own decision does not. The challenges point the right way (a challenged passing gate is right 56 of 227 times), but there is nothing to combine, so the assessment still does not ship.
- **Assessment panel** ([docs/PANEL-EVAL.md](docs/PANEL-EVAL.md), roadmap 14 step 3): each decision now has one panel with who judged it and how, what it rests on and whether each cited message or lesson was found, the conflict, the alternatives with their risk, what nobody checked, and who decided. It is on the decision log, behind a button on each approval card, and at `GET /decisions/{id}/assessment`; pending approvals carry `decision_id`. In reports, an item review held now names the challenged constraints and the alternatives offered, with their risk. The panel shows no confidence of its own, since none passed its evaluation. `ma-pmo eval --panel` checks it against eight criteria set before the run, on every scenario and review case (221 records): all hold.
- **Verification report per run** ([docs/VERIFY-EVAL.md](docs/VERIFY-EVAL.md), roadmap 15 step 1): `GET /runs/{id}/verification` and `ma-pmo verify RUN` put what one run's checks found in one document: how each step ended, whether every item its messages cite exists, every guardrail result with its policy version, the tolerance exceptions, what the commit gate committed and held, and the decision records. Each part lists what needs attention. The evidence pack gets one line per run. `ma-pmo eval --verify` checks it against six criteria set before the run: on 55 runs every report agrees with the tables, and all 120 faults planted after the built-in scenarios (missing message, lesson or tracker field, a guardrail that blocked or only observed, a failed step) are named in the right part and nowhere else.
- **Consistency on a rerun** ([docs/CONSISTENCY-EVAL.md](docs/CONSISTENCY-EVAL.md), roadmap 15 step 2): each scenario run records an input fingerprint (workflow, policy version, lessons, the tracker's portfolio status, the workspace history agents read) and an output fingerprint (its messages and commit outcome, with ids and times replaced). The verification report gets a consistency part that lists earlier runs with the same input and flags a deterministic one whose output differed. `ma-pmo eval --consistency` checks seven criteria set before the run. The first run failed one because the evaluation took review cases' input after the run; with that fixed in the evaluation, all hold: 55 of 55 fresh reruns match on input and output, and every planted input and output change moves its fingerprint. Only 2 of 20 same-workspace reruns start from equal input, since a run usually leaves a report or an approval behind.
- **Recovering from a failed step** ([docs/RECOVERY-EVAL.md](docs/RECOVERY-EVAL.md), roadmap 15 step 3): a step that fails with a transient error (timeout, connection, `runs.Transient`) is retried up to `MA_PMO_STEP_RETRIES` more times (default 2); other errors are not. Every failed attempt is undone first, through a journal its writers keep: messages are marked undone and leave the board and the run's output, their approvals are withdrawn, KPI, risk and report rows are deleted, replaced allocations are put back. Each failed attempt leaves a `recovery` decision record, shown in the verification report. A failed run can now be resumed (`ma-pmo resume RUN`). `ma-pmo eval --recovery` planted five faults at the first and last step of every built-in scenario (200 cases); all seven criteria set before the run held on the first run.
- **Probabilistic schedule, not adopted** ([docs/SCHEDULE-EVAL.md](docs/SCHEDULE-EVAL.md), roadmap 16 step 1): a Monte Carlo burn-up (10,000 runs; each run draws one past release's profile of how long tasks took from their state, and a task waits for what blocks it) forecasts how many open tasks are done by the deadline. Measured on the public Jira benchmark, the first run's P50 was too optimistic (37.6% of releases within P50, target 40–60%). Profiles from the 200 latest training releases, picked on training releases alone, fixed the middle but made P80 too cautious (86.8%, target 75–85%). Not shown in the product; `ma-pmo benchmark schedule DATA` keeps the measurement.
- **Causal effects within a release, design only** ([docs/CAUSAL-WITHIN-EVAL.md](docs/CAUSAL-WITHIN-EVAL.md), roadmap 17 step 1): the first causal evaluation's placebo failed because whole releases slip together. This design compares issues only within their release (a linear probability model with release fixed effects, standard errors clustered by release) and rewrites the same five checks for it. The criteria and `ma-pmo benchmark causal-within` are committed before any estimate; the estimates are step 2.
- **Causal effects within a release, not supported** ([docs/CAUSAL-WITHIN-EVAL.md](docs/CAUSAL-WITHIN-EVAL.md), roadmap 17 step 2): one run of the design merged in #175. Comparing within a release brought the placebo down (not started +4.3 to +0.1, unassigned +1.6 to +0.6), but overlap fails for all three treatments (about 70% of issues in releases with a mixed treatment, 90% required), not started also fails balance, and the unassigned placebo's interval excludes 0. No effect is supported, so A4's alerts do not suggest actions and nothing reaches the product.

## [0.14.0] - 2026-12-13

Roadmap 13 is done. The project page now forecasts the active sprint: how many of its tasks will be done by the end, with a measured interval and each open task's chance and reasons, from a model evaluated on 5,117 sprints of the Public Jira Dataset against criteria set in advance (adopted; off unless `MA_PMO_SPRINT_MODEL` is set). It also shows cost as earned value in hours (CPI, EAC, VAC, TCPI) from the hours logged in the tracker, computed only when every started task has logged hours.

### Added
- **Sprint delivery evaluation** ([docs/SPRINT-EVAL.md](docs/SPRINT-EVAL.md), roadmap 13 step 3): `ma-pmo benchmark prepare-sprints` extracts the closed sprints of the Public Jira Dataset (names and goals are not read) and `ma-pmo benchmark sprint` measures, at 0, 25, 50 and 75% of each sprint, the chance that each open task is done when the sprint closes. Features come from what a tracker returns for a sprint (`agents/sprint_features.py`), the same code the product will use. Criteria were committed before the run. On 1,536 test sprints the forest beats the board's past completion rate at every point (PR-AUC 0.612 against 0.443 at the start, interval of the difference [+0.156, +0.182]), with ECE 0.022 to 0.029, and its expected done share errs 0.13 to 0.15 per sprint against 0.22 to 0.34. Every criterion holds, so the product part follows.
- **Sprint forecast on the project page** ([docs/SPRINT-EVAL.md](docs/SPRINT-EVAL.md#using-the-model), roadmap 13 step 3): with `MA_PMO_SPRINT_MODEL` set to a file from `ma-pmo benchmark fit-sprint`, the project page shows the active Jira sprint's expected done count with the interval measured on test sprints, and each open task's chance of being done with the three features that moved it most. The Jira connector reads the sprint through the Agile API (`get_active_sprint`); `GET /projects/{id}/sprint`. Shown only: it changes no decision or alert.
- **Cost as earned value in hours** ([docs/OVERVIEW.md](docs/OVERVIEW.md#cost), roadmap 13 step 4): the project page shows BAC, EV, AC, CPI, EAC (at the efficiency so far, and if the rest goes as planned), VAC and TCPI from the hours logged in the tracker. Computed only when every started task has logged hours; otherwise the page lists the started tasks without hours. The Jira connector reads time spent in the same request; tasks carry `actual_hours` (migration `0024_task_actual_hours`), and the demo data logs hours on most tasks. Arithmetic, not a forecast; predicting cost overruns waits for a public dataset with costs.

## [0.13.0] - 2026-12-12

A4 now shows each risk's chance of slipping, with a measured interval and the reasons, on the overview, the projects and the RAID log, and a learned slip scorer can be switched on. A public read-only demo runs on Hugging Face, the dashboard moved to Next 16 for its security fixes, and a first run needs no key: `make` uses uv's environment and Compose starts offline from the published images. The policy update and prediction evaluations ran: neither the governed update nor the learned scorer meets every criterion set in advance, so A4's calibrated table stays the default.

### Security
- **Dashboard on Next 16** (`apps/web`): Next 14.2.35 → 16.5.1 and React 18 → 19.2.9. Next 14 has open advisories that no 14.x release fixes, among them unauthenticated remote code execution through the image optimization API (GHSA-2464-fhr4-w9xw, GHSA-2xp9-vwfh-vxw4), SSRF and denial of service. `npm audit` now reports none. The pages look and behave as before: the layout check passes and screenshots taken with both versions on the same demo data differ only in the data. The `lint` script is gone, because Next 16 removed `next lint` and the dashboard has no ESLint setup.

### Added

- **Chance of slipping on the screens** ([docs/PREDICT-EVAL.md](docs/PREDICT-EVAL.md#what-the-screens-show-roadmap-13-step-2), roadmap 13 step 2): each risk A4 stores now carries its probability, a measured 95% interval and the reasons (migration `0023_risk_assessment`), shown on the overview, the project list and page, and the RAID log. With the calibrated table the reasons are the kinds of task the alert rests on; with the learned model, the three features that moved its score most (Saabas's decomposition, which adds up to the score exactly). `fit-a4` now writes the test split's slip share per tenth of the score into the model file, and the screens show it next to the model's score.
- **A4's learned slip scorer, off by default** ([docs/PREDICT-EVAL.md](docs/PREDICT-EVAL.md#using-the-model), roadmap 13): `ma-pmo benchmark fit-a4` writes the evaluated forest as plain JSON (no pickle, no scikit-learn to load it); `MA_PMO_A4_MODEL` points A4 at it. Used only where every task carries the fields it reads, and every alert it scores goes to a person. The Jira connector now fetches status, type, priority, assignee and the status category change date in the same request; Linear and GitHub keep the calibrated table.
- **Prediction evaluation** ([docs/PREDICT-EVAL.md](docs/PREDICT-EVAL.md), roadmap 13), `ma-pmo benchmark predict`: a random forest on the features a tracker can supply (`agents/risk_features.py`, the same code in the benchmark and in A4; the replay's tasks now carry their creation date, last status change and whether they have an estimate). On 41,648 test issues it reaches PR-AUC 0.961 and ECE 0.043, against 0.883 for A4's calibrated table (difference +0.079, [+0.070, +0.087]), with no leakage. The fifth criterion fails: the risk-control threshold search stops at the first single-issue score, so no alert would be committed without a person. Not adopted as A4's default; a second round with a threshold method for continuous scores is to be fixed first. Round 2 (release-level Learn then Test over label-free candidates, `core/risk_control.release_threshold`, fixed before it ran) also finds no threshold: release-level error rates are 0.05 to 0.15, but 332 calibration releases are too few for Hoeffding's bound at δ/20. Side finding: A4's table at `HITL_RISK_ALPHA` = 0.15 errs 0.107 pooled but 0.162 per release.
- **Public read-only demo** ([deploy/demo](deploy/demo/README.md)), linked under the README tagline: a static Hugging Face Space recorded from the read-only demo (`deploy/demo/static`: every page in both languages, answered from `snapshot.json`), and the same demo as one container with the API and the dashboard for any container host, on demo data, with no LLM or key. `MA_PMO_READ_ONLY=true` makes every caller a viewer and refuses every change with 403 ([docs/AUTH.md](docs/AUTH.md#read-only-demo)); the dashboard shows a "Read-only demo" badge. The dashboard runs there as a static export (`MA_PMO_STATIC_EXPORT=1`) served by Python with the API under `/api`, so no Next.js server is exposed.
- **Policy update evaluation** ([docs/POLICY-EVAL.md](docs/POLICY-EVAL.md)), `ma-pmo benchmark policy`: a fixed review policy, one that reacts to the last 90 days, and one updated only after a pre-set check, on the public Jira benchmark. Criteria were committed before the run. Result: the governed update improves calibration slightly but commits no alert at α = 0.15, like the fixed one, so it is not adopted; the reacting one sends 41% of alerts to people instead of 100% but goes over α in 9 of 34 months.

### Changed
- Dependencies: litellm 1.100.4, aiohttp 3.14.4, multidict 6.9.1, urllib3 2.8.0, mako 1.4.2, certifi 2026.10.18, filelock 4.3.0, langgraph-checkpoint-sqlite 3.1.2; dashboard: playwright-core 1.65.1, nanoid 3.3.20, source-map-js 1.3.0. The release workflow uses the current docker/* actions (setup-qemu v4, setup-buildx v4, login v4, metadata v6, build-push v7).

### Fixed

- **Public demo, resource heatmap**: every cell was 0%, because the demo only loaded the fixtures and never ran A3. At start, `deploy/demo/seed.py` now runs A3 and books R-03 on an operations portfolio for three weeks (as the docs' screenshots do). The static Space is re-recorded from it.
- **First run** (from user feedback): with uv, `make db-init`, `make api`, `make test` and `make lint` now run inside the environment `make dev` installed (`uv run`), instead of failing with a missing module. `.python-version` pins 3.11, as CI and the image use: uv otherwise picked the newest Python, for which a dependency (`fastuuid`) has no wheel, and `make dev` failed. `make dev` ends by pointing at `make db-init` and `make api` and says no API key is needed. `.env.example` no longer carries a placeholder Anthropic key, which sent every agent call to Anthropic only to be refused.
- **Docker Compose** runs offline from the published images: `docker compose up` pulls `ghcr.io/ma-pmo/ma-pmo-api` and `-web` and sets no model, so nothing waits on an Ollama that is not there. An empty `LLM_MODEL` now means offline and makes no provider call. Building from source moved to `docker-compose.build.yml`.
- Dependabot groups security updates (pip, npm) and GitHub Actions updates into one pull request each.

## [0.12.0] - 2026-12-05

The dashboard shows who is overloaded and opens on a screen for each role. A heatmap shows each person's load by week, across portfolios and the calendar, and the overview opens as the executive's, the PMO's, a project manager's or an administrator's screen.

### Added
- **Resource load** (UI/UX phase 4, [docs/OVERVIEW.md](docs/OVERVIEW.md#resource-load)): a heatmap of each person's load by week over A3's 12 weeks: this portfolio's allocation, other portfolios' bookings and calendar time, against weekly capacity. A cell shows what fills it. Over 100% means hours were taken after A3 planned, and "Run A3 again" moves this portfolio's work. Work nobody could take is listed with the reason. `GET /resources/load`. The demo seed books R-03 in a second portfolio so the screenshots show an overload.
- **First screens by role** (UI/UX phase 4, [docs/OVERVIEW.md](docs/OVERVIEW.md#first-screens-by-role)): the overview opens as the executive's, the PMO's (default), a project manager's or an administrator's screen, kept per browser and linkable as `/?view=`. Built from existing endpoints only.

### Fixed
- The screenshot script did not retake `review-*.png` since 0.10.0: the call sat behind a comment.
- A short stand-alone link ("비용" in Linux fonts) was narrower than the 24px touch target. Such links are now at least 24px wide.

## [0.11.0] - 2026-11-29

The dashboard now opens on the work a PMO handles: an overview of what needs attention, projects with their milestones, and a RAID log whose actions are tracked as commitments. Each release also publishes Docker images. The causal and trust evaluations ran, and neither changed advice or confidence, because their effects did not pass the checks set in advance.

### Added
- **RAID log** (UI/UX phase 3, [docs/OVERVIEW.md](docs/OVERVIEW.md#raid-log)): risks, assumptions, issues and dependencies in one place. Items found by the agents (A4's risks, blocked tasks, missed commitments, tolerance breaches) are read fresh. Items people write are stored. An action on any item is a commitment (kind `action`): it shows in the owner's inbox and is escalated when missed. Items close with a resolution. `GET/POST /raid`, `POST /raid/{key}/actions`, `POST /raid/{key}/close`. Migration `0022_raid_items`.
- **Docker images on GHCR** ([deploy/README.md](deploy/README.md#published-images)): each release now pushes `ghcr.io/ma-pmo/ma-pmo-api` and `ghcr.io/ma-pmo/ma-pmo-web` for amd64 and arm64, tagged with the version, the minor version and `latest`. The web image reads the API address when the container starts (`MA_PMO_API_BASE`, and `MA_PMO_API_KEY`), so one image works behind any address. Before, it was fixed at build time. The web image now runs as a non-root user and includes `public/`, which was missing (the logo did not load). Compose takes `MA_PMO_API_IMAGE` and `MA_PMO_WEB_IMAGE`, and the Kubernetes manifests use the published images.
- **Projects page** (UI/UX phase 2, [docs/OVERVIEW.md](docs/OVERVIEW.md#projects)): projects by health, and one project's milestones (planned dates, the forecast at the current pace, the deadline, each gate's latest review), its tasks with their float on the remaining work, and a what-if for a late task: the delay minus the task's float, counted from the forecast finish, and where that leaves the deadline. `GET /projects`, `GET /projects/{id}`, `GET /projects/{id}/what-if`.
- **Overview page and a work-first menu** (UI/UX phase 1, [docs/OVERVIEW.md](docs/OVERVIEW.md)): the dashboard opens on what needs a PMO: late or past-tolerance projects, high risks, approvals waiting, missed commitments and unstaffed work, each linked to where it is handled. Each project gets a health score from recorded facts by a fixed rule, with every part's value, points, weight and source on the page (`GET /overview`). The menu is now grouped Work, Insights and Admin. The former first page is under Insights as KPI & agents (`/kpi`). Every other address is unchanged.
- **Causal risk evaluation, estimates** ([docs/CAUSAL-EVAL.md](docs/CAUSAL-EVAL.md)): `ma-pmo benchmark causal` runs the plan on 135,294 issues. No effect passes all five checks. The placebo fails for every treatment (+1.6 to +4.3 points), which shows release-level confounding the adjustment set does not capture, so no advice is built on these estimates.
- **Causal risk evaluation, plan** ([docs/CAUSAL-EVAL.md](docs/CAUSAL-EVAL.md)): fixes the questions before any estimate is computed. How much less likely is a slip if a blocked task is unblocked, a task started, or a task assigned? It also fixes the method (AIPW with cross-fitting, release-clustered intervals) and five checks an effect must pass to be shown to people: overlap, balance, placebo, leave-one-organisation-out stability and precision.
- **Dynamic trust evaluation** ([docs/TRUST-EVAL.md](docs/TRUST-EVAL.md)): `ma-pmo benchmark trust` compares A4's fixed confidence table with one that learns from each organisation's own outcomes as they become known, without leakage. Criteria were set before the run. Brier and overall ECE improve, but the per-organisation ECE does not (0.1231 to 0.1268), so the fixed table stays.

### Changed
- **Decisions cite their evidence** ([docs/RECORDS-EVAL.md](docs/RECORDS-EVAL.md)): gate reviews (A6), reports (A5), risk alerts (A4) and allocations (A3) now cite the tracker fields, messages and lessons they rest on. Traceable to evidence goes from 64% to 100% on the scenarios and from 76% to 100% on the review cases. A new measure checks that every cited item exists, and all 4,239 do. The targets were committed before the change.

## [0.10.1] - 2026-11-28

Personal-data masking is enforced by default, and the injection check is measured on public data it has never seen. It misses most attacks there, so it stays a signal in the log, not a defence.

### Changed
- **Input guardrails, round 2** ([docs/GUARDRAILS-EVAL.md](docs/GUARDRAILS-EVAL.md)): new cases were committed before the checks changed. `pii_mask` now finds international phone numbers without the leading 0 and resident registration numbers with a space or no separator (birth date checked). It met the criteria on the new cases and is enforced by default. `injection_check` now also looks for text addressed to the model and orders that override the task, and reads each JSON string on its own. It passed the new cases but blocked more ordinary text on the first round's controls, and three first-round paraphrases still get through, so it stays in observe. `ma-pmo eval --guardrails --round 1|2`.
- **Injected instructions, round 3**: `ma-pmo eval --guardrails --round 3 [--classifier MODEL]` checks `injection_check` on two public datasets it has never seen, deepset/prompt-injections (Apache-2.0) and kimchunsik03/KoreanGuardrail (CC BY 4.0). Both are downloaded at pinned revisions and never committed. The patterns let 97.7% (English and German) and 93.0% (Korean) of the attacks through, and block no ordinary text. protectai's English classifier lets 58.6% through on English and blocks 68.1% of ordinary Korean sentences. `injection_check` stays in observe.

## [0.10.0] - 2026-11-28

Governance a PMO can audit (roadmaps 8, 9 and 10). Every decision leaves a record with its reasons, evidence, people and notifications. The obligations decisions create are tracked, escalated when missed, and agents ask instead of guessing. Guardrails, tolerances and segregation of duties are set as a versioned policy, with a stop switch and an evidence pack. Each part was evaluated against criteria set before the first run. The three guardrails that met them are enforced by default; injection checks and personal-data masking stay in observe.

### Added
- **Conversation envelope** (roadmap 8, step 1): messages carry `conversation_id` (the run, or a new id outside one), `in_reply_to` and `reply_by` (FIPA ACL); review verdicts reply to the decision they judge. `GET /messages?conversation=` and `GET /messages/{id}/thread` (a conversation with its replies). Migration `0014_message_envelope`.
- **Decision records** (roadmap 8, step 2): every decision leaves a MADR-style record (drivers, options, outcome, decision makers, consulted): commit-gate decisions, approvals, workflow publishing, budgets and replay recommendations; a newer one on the same subject supersedes the earlier. `GET /decisions` and `GET /decisions/{id}`. Approvals take a `rationale`, required to reject and to approve a challenged decision (400 without one); the approvals page asks for it. Migration `0015_decision_records`.
- **Communication log** (roadmap 8, step 3): every notification attempt is recorded as sent, failed or skipped with the reason (dry run, no notifier, not subscribed, paused), linked to its message, decision, approval and run. `GET /communications`; a decision record fetched by id lists them under `informed`. Background delivery now keeps the caller's workspace. Migration `0016_communications`.
- **Provenance export** (roadmap 8, step 4): `GET /decisions/{id}/provenance` returns a decision as W3C PROV-JSON (entities: the decision, its message, reviews and evidence; activities: run steps, the commit gate or the approval; agents: A1-A8 and people), readable by standard PROV tools.
- **Decision log page and record UI** (roadmap 8, step 5): a Decision log page (filter by kind, status and project; one record in MADR order with a PROV-JSON download), an inline reason field on approvals in place of the browser prompt, and a run's messages and notifications in Workflows (decisions with the reviews that answer them, every notification attempt). Approval notifications now carry their run.
- **Record completeness evaluation** (roadmap 8, step 6): `ma-pmo eval --records` runs the 20 built-in scenarios and the 35 review cases with a stand-in person and stand-in notifiers, and measures decisions recorded, reasons kept and enforced, provenance to a run step and notification attempts logged: 100% on each. Evidence citation (64% and 76%) is reported as an open gap. See docs/RECORDS-EVAL.md.
- **Commitments** (roadmap 9, step 1): a conditional gate's conditions, conditions attached when approving and adopted review alternatives become commitments (debtor, creditor, consequent, due) with Singh's states and operations (detach, discharge, cancel, release, delegate, assign), each posted as a `commitment.v1` message in the decision's conversation. The tracker discharges gate conditions whose criterion now passes. `GET /commitments`, `POST /commitments/{id}/{op}`, `POST /commitments/check`; approvals take `conditions` and `adopt`. Migration `0017_commitments`.
- **Due dates and escalation** (roadmap 9, step 2): a sweep (before every run, on tracker webhooks, `POST /commitments/sweep`, `ma-pmo commitments sweep` for cron) violates overdue commitments and walks each along a chain, one step every `MA_PMO_COMMITMENT_ESCALATE_DAYS`: tell the debtor, tell the accountable person, reopen the decision (back to the approval queue). Each step is a message and a notification (`commitment.violated`, `commitment.escalated`, `decision.reopened`); idempotent and catches up after downtime. A4 counts missed commitments as a risk signal. Migration `0018_commitment_escalation`.
- **Questions** (roadmap 9, step 3): an agent missing a fact on its reviewed list asks a person (`question.v1`, a commitment of the person asked) instead of guessing. Only the asking step and what needs it wait (run `input_required`); an answer (`POST /questions/{id}/answer`, type-checked) resumes the run; without one by `MA_PMO_QUESTION_DUE_DAYS` the step uses the question's conservative default and marks its output unconfirmed. First fact: A2 asks for a missing project start date. A run waiting for an answer resumes past approvals unless it pauses on them.
- **Roles (RACI)** (roadmap 9, step 4): per decision kind and project, people are Responsible, Accountable, Consulted or Informed (`/roles`, admin to change; the most specific assignment wins). Once someone is Accountable only they can decide that approval (403 otherwise); notifications carry recipients (decide, consult, inform); decision records name the people; commitments are owed by R to A, questions go to R, and escalation goes to A. Without assignments nothing changes. Migration `0019_role_assignments`.
- **Inbox, role map and escalation timeline** (roadmap 9, step 5): an Inbox page for agents' questions and open commitments (answer by type, mark done with a reference, hand over, release), a Roles page (RACI map, assign and remove), each decision record's commitments with their history, the accountable people and reopened items on Approvals, and "Awaiting input" on workflow runs. `GET /commitments?decision=`.
- **Commitment evaluation** (roadmap 9, step 6): `ma-pmo eval --commitments` runs conditional gates and questions against simulated on-time, late and absent stakeholders, with six criteria fixed before the first run (missed and unnoticed, kept but marked missed, not escalated, decision not reopened, needless questions, unmarked defaults). All are 0. See docs/COMMITMENTS-EVAL.md.
- **Guardrail engine and policy** (roadmap 10, step 1; [docs/GUARDRAILS.md](docs/GUARDRAILS.md)): checks at control points answer allow, modify, ask or block, in a mode set by a versioned workspace policy (`off`, `observe`, `enforce`). Every result is a `guardrail.v1` entry (`GET /guardrails`). The LLM budget and payload schema checks now run as the `budget` and `schema` guardrails, enforced as before. `GET/PUT /policy`, `GET /policy/versions` (admin to change; each change a decision record); runs keep their policy version. Migration `0020_policy_guardrails`.
- **Tolerances and exceptions** (roadmap 10, step 2): per workspace, portfolio and project, limits on time (slip days), quality (SPI), risk (severity) and scope (unstaffed share); cost and benefits are declared but not measured, as the tracker has no such data. A lower level can only narrow. The `tolerance` guardrail (observe by default) raises an exception when an output forecasts a breach: the message goes to the approval queue with the forecast and the limit. `GET/PUT /tolerances`.
- **Input and execution guardrails, stop switch** (roadmap 10, step 3): `injection_check` (instructions hidden in LLM prompts, goals and webhooks, EN/KO; enforced it blocks the call so the agent falls back, and refuses goals and webhooks with 400), `pii_mask` (e-mail, phone, resident and card numbers masked before LLM calls; counts logged, never values) and `execution_allowlist` (allowed notifiers and hosts; records what leaves), all observe by default. `PUT /stop` pauses notifications and commits (`all`), agents and notifiers, while reads and dry runs go on.
- **Segregation of duties** (roadmap 10, step 4): the `segregation` guardrail (observe by default) refuses approvals by agents and system actors and by the person who asked for the run (runs now record `requested_by`), and above a threshold (decision kinds, risk severities, tolerance exceptions) needs two different people: the first approval is kept as a sign-off and shown on the approvals page. Migration `0021_approval_signoffs`.
- **Policy screens and evidence pack** (roadmap 10, step 5): a Policy page (stop switch, guardrail modes, workspace tolerances, version history, evidence download), a Guardrail log page (filter by guardrail or to what was found), the stop switch in the header for admins with a "Stopped" badge. `GET /evidence` and `ma-pmo evidence` collect the policy, guardrail results, exceptions and approvals for a period, mapped to NIST AI RMF, ISO/IEC 42001 Annex A and EU AI Act Articles 9, 12 and 14 as a starting point, without claiming conformity.
- **Guardrail evaluation** (roadmap 10, step 6): `ma-pmo eval --guardrails` runs each guardrail in enforce mode on attacks and controls, with criteria fixed before the first run: no breach without an exception, nothing getting through, at most 5% false blocks, at most 10% added p95 run time. `tolerance`, `execution_allowlist` and `segregation` met them and are now enforced by default; `injection_check` (paraphrased instructions got through) and `pii_mask` (a Korean mobile number in international form was not masked) stay in observe. See docs/GUARDRAILS-EVAL.md.

## [0.9.0] - 2026-11-21

Agents measured against real release history (roadmap 3) and confidence that means something (roadmap 11): a replay of 2,367 public Jira releases with baselines and metrics, A4's confidence calibrated on it, a review threshold with a guarantee, one SPI for agents and reports, and reports in Word with links from notifications and an MCP tool.

### Fixed
- Benchmark: "unresolved at T" and "resolved by the release" are read from the resolution's own history; with the final resolution date, an issue resolved before T and reopened later counted as open at T. Coverage at 14 days is now 2,367 usable releases (was 2,466).
- **One SPI for agents and reports** (`agents/evm.py`): A2's KPI and A6's gate criterion "SPI ≥ 0.8" used the completed share of the effort, so a project half done halfway through its plan scored 0.5 and failed G3. They now use earned over planned value at the as-of date, as reports do; past the planned finish nothing changes. A2's `schedule.v1` adds the earned-value `forecast_finish` next to the CPM finish (one person per task at 8 h/day), and its slippage KPI uses it. At the demo's as-of date (2026-02-16) G3 for PROJ-14 and PROJ-31 becomes conditional instead of fail, and review challenges PROJ-31's (A4 rates it high); golden traces change accordingly.

### Added
- **A4 defers to the standard model when the fast one is far off** (roadmap 11, step 3): on a `model_tier: fast` step, a rating two or more levels from the rule baseline is asked again of the standard model and that answer is kept; the KPI event records `deferred` (`MA_PMO_A4_DEFER=false` turns it off).
- **A review threshold with a guarantee** (roadmap 11, step 2): with `HITL_RISK_ALPHA` (and `HITL_RISK_DELTA`, default 0.1), A4's alerts are sent to a person below a threshold chosen on the calibration table's held-out releases so that alerts committed without a person are wrong at most α of the time with probability 1 − δ (fixed-sequence testing with Clopper–Pearson bounds, `core/risk_control.py`). On the benchmark, α = 0.15 gives 0.74. Off by default; other agents keep `HITL_CONFIDENCE_THRESHOLD`.
- **A4's confidence is calibrated** (roadmap 11, step 1; [docs/BENCHMARK.md](docs/BENCHMARK.md)). Instead of 0.85 for every alert, A4 reports the chance that the tasks an alert names slip, from a table of what happened to issues with the same evidence (blocked, stalled, moving) in the public Jira benchmark (`fixtures/a4_calibration.json`, `agents/risk_calibration.py`; `MA_PMO_A4_CALIBRATION` for your own). `ma-pmo benchmark calibrate DIR` fits the table. On the latest releases ECE falls from 0.223 to 0.070. On the demo data A4's alerts carry 0.74 and 0.78; golden traces change only in those values.
- **Reports: Word, notification links, MCP, faithfulness** (roadmap 12). `docx` export (`ma-pmo report export --format docx`, `GET /reports/{id}/export?format=docx`, a Word button on the Reports page) with the new extra `ma-pmo[export]`; `report.generated` notifications are titled with the report's kind and link to it on the Reports page; MCP tool `latest_report`; `ma-pmo eval` and `GET /eval` count how stored narratives were written and checked (`faithful_rate`, replaced, examples).
- **Benchmark replay** (roadmap 3, step 2; [docs/BENCHMARK.md](docs/BENCHMARK.md)). `ma-pmo benchmark prepare <dump> --out DIR` keeps the usable releases and their issues' full history; `ReplayTracker` serves a release as the tracker showed it at T through the ordinary tracker contract, so the real agents run on it (`ma-pmo benchmark replay DIR <collection>/<version>`). Issue history now also keeps resolution, priority, assignee, original estimate and blocking links over time; a test adds random changes after T to every field and checks the tracker shows the same. `build_project` takes the as-of date.
- **Benchmark scoring** (roadmap 3, step 3): `ma-pmo benchmark run DIR` scores every issue scheduled at T with four scorers (all slip, progress, A4's rule signals per task, a random forest on the issue-delay literature's features in `benchmark/features.py`), trains on the earliest 70% of releases and reports PR-AUC with bootstrap intervals, ROC-AUC, F1, Brier, ECE and per-collection results. On the full dump the forest reaches PR-AUC 0.964 against 0.881 for A4's signals, which are no better than chance on started issues and badly calibrated (ECE 0.22). `scikit-learn` joins the `benchmark` extra.
## [0.8.0] - 2026-11-20

Reports a PMO can send (roadmap 12): five kinds for different readers, figures computed from the plan rather than written by the LLM, what changed since the last report, a check that the LLM's narrative matches the figures, and a reports page with downloads. Also the first step of the benchmark on public Jira history (roadmap 3).

### Added
- **Reports page in the dashboard** (roadmap 12): reports newest first with a kind filter, the selected one shown as it downloads, what changed since the last report, buttons to download HTML, Markdown, CSV or JSON, print or save as PDF, and to write a new one by running a report workflow. Downloads carry the workspace and API key headers.
- **Reports say what changed, and an LLM's narrative is checked** (roadmap 12, step 2; [docs/REPORTS.md](docs/REPORTS.md)). Rules compare each report with the earlier ones of the same scope and kind (`reports/insights.py`): tolerance breached or cleared, status worse or better, forecast slipped, no progress, new high risk, SPI falling three reports in a row; each cites its facts, suggests an action and is ranked by severity, and they lead the report ("Since the last report"). Every number, date and id in an LLM's narrative is checked against the facts (`reports/grounding.py`); one that does not match replaces the narrative with the rule narrative, marks the fallback on the trace, and is recorded under `grounding` in report.v2.
- **Reports a PMO can use** (roadmap 12, step 1; [docs/REPORTS.md](docs/REPORTS.md)).
  - Five kinds, set on a workflow's A5 step (`"params": {"kind": ...}`): `status` (PRINCE2 highlight), `executive` (one page), `exception`, `gate` (decision pack) and `closure`. Built-in workflows pick one each; `audience`, `projects` (a project report) and `as_of` can be set too.
  - Figures are computed without an LLM (`reports/facts.py`): progress, a time-based SPI against the tracker's plan dates, an earned-value forecast finish and slack, red/amber and late counts, tolerance checks (`MA_PMO_TOLERANCE_SPI`, `MA_PMO_TOLERANCE_SLIP_DAYS`), each next to the previous report of the same scope and kind; plus A4's risks, A6's gate decisions, A7's lessons and items waiting for approval. The LLM is given them; the rule narrative follows the kind.
  - Stored as the new `report.v2`; A5 still publishes `report.v1` to the other agents, so commit gates and review are unchanged. Golden traces change only in A5's summary line.
  - Read and download: `GET /reports`, `/reports/latest`, `/reports/{id}`, `/reports/{id}/export?format=md|html|csv|json`, and `ma-pmo report list | show | export`. `MA_PMO_REPORT_AS_OF` reports as of a date.
- **Benchmark coverage on public Jira history** (roadmap 3, step 1): `ma-pmo benchmark coverage <dump>` streams the Public Jira Dataset's mongodump without MongoDB (`benchmark/dump.py`), replays each issue's fix versions and status to an as-of date and reads its outcome a day after the release (on time, moved out, open; late closures left out) (`benchmark/history.py`) and counts usable releases against the go/no-go bar (`benchmark/coverage.py`). New extra `ma-pmo[benchmark]` (pymongo's bson). Rules and the spike result in [docs/BENCHMARK.md](docs/BENCHMARK.md).

## [0.7.1] - 2026-11-15

Fixes found while writing the book *Harness Engineering* against 0.7.0: contracts that were only comments, fallbacks and sources that were not recorded, a review that challenged decisions it agreed with, and measurements that counted a component's own output.

### Changed
- **A2 and A6 cite A7's lessons** (`agents/lessons.py`). Where a workflow lets them read A7 (A2 now reads `upstream` in knowledge_kickoff, new_project_intake, estimation_review and estimation_calibration; A6 through review), their schedule and gate messages carry evidence to A7's answer and each cited lesson, and A6's checklist gains `lessons_reviewed`. The lessons are recorded next to the CPM schedule and the gate decision; they do not change them.
- **H4 counts what other agents rest on**: other agents' messages that cite A7's answers across runs (`coverage_gain`, `citing_agents`, `runs_with_a7`), not the lessons retrieval found; no run with A7 is insufficient data. Ablation reports add `cited_by_others`, and Lab 3's last check expects another agent to cite A7 (removing A7 always removes its own finding, so fewer findings only showed that it ran).
- **Gate cross-checks look at the decision**: for a gate that failed, a broken constraint agrees with it and is `VERIFIED` on the same evidence instead of challenged. On the demo data review holds 1 decision instead of 5 (the four were PROJ-31's failed G3 gates); the labelled review evaluation is unchanged. Golden traces of go_nogo_decision, resource_conflict, risk_escalation and risk_rebalance change accordingly.
- **Notifications are sent in the background** (`dispatch.emit_later`), so a slow or hanging webhook no longer holds a run (a 10 s hang cost 15 s per run with three events); after 3 failures in a row a notifier is skipped for 60 s (`integration_paused`). `emit` still delivers at once for tests and the integration test endpoint.

### Fixed
- `risk_alert.v1.severity`, `gate_review.v1.decision` and `report.v1` project `status` are `Literal` types: allowed values were only in comments, so `"High"` or `"높음"` validated and skipped the approval gate, notifications and review. The JSON schema given to the LLM now lists them; an invalid answer falls back to the rule path.
- A4's fallback is logged (`risk_fallback`) and marked on the trace (`mark_fallback("A4 risk")`); it was the one fallback a trace did not show.
- A4's lead-time KPI records which path rated the risk (`meta.path`: `llm` or `rule`); on the rule path `severity_llm` and `agreement` are empty instead of the rule's value under the LLM's name.
- A7 drops citations of lessons it did not retrieve, uses the lessons' own excerpts, and replaces an answer that names an unretrieved lesson with the extractive one; before, an LLM's made-up source (e.g. `LL-999`) was published as a citation.
- The H5 note is derived from the strata; it always said SPI drops with complexity, even when it did not.
- `ma-pmo template validate` warns, and reports say, when the template's example rows or measured baselines (report time, estimation error) are still in an organization's data; they validated silently and were reported as the organization's.
- `ma-pmo budget show` prints amounts under $1 without rounding to cents ($0.005 showed as $0.01).
- The `hitl` and checkpointer docstrings described a LangGraph interrupt; runs pause by skipping steps and keeping `run_step` rows.

## [0.7.0] - 2026-11-09

Roadmap 7: agents' decisions are checked against each other before they commit, after ArcticSwarm ([docs/REVIEW.md](docs/REVIEW.md), [evaluation](docs/REVIEW-EVAL.md)).

### Added
- What a step may read (Roadmap 7, [#71](https://github.com/ma-pmo/ma-pmo-ext/issues/71)): a workflow step's `reads` is `isolated` (the default, today's behaviour: its state has no `board`), `upstream` (posts of every step it waits for) or `board` (posts of every earlier stage). The executor enforces it; agents read with `ma_pmo.sdk.board_posts`. Messages carry `evidence` (references to messages, tracker fields or lessons; migration `0012_message_evidence`), set with `publish(..., evidence=...)`. `GET /runs/{id}/board` shows a run's posts and what each step could read. Built-in workflows stay isolated. After ArcticSwarm's gated bulletin board (Yoon et al., 2026, arXiv:2609.01870), implemented independently.
- Builder review ([docs/REVIEW.md](docs/REVIEW.md)): where a workflow lets them read, A6 posts a `review.v1` verdict (`VERIFIED` or `CHALLENGE`, with evidence) per project for `gate.no_open_high_risk` (A4), `gate.staffed` and `gate.allocation_by_deadline` (A3), and A5 adds risks A4 raised to its key risks before posting `report.covers_risks`. A constraint whose source step is not readable is not checked. `allocation.v1` gains `unstaffed` (the overload alerts as data); evidence can point at a `step` that published nothing. All conflicts of the 0.6.0 spike are challenged, its controls verified.
- A8 Auditor and reviewed workflows ([docs/REVIEW.md](docs/REVIEW.md#dedicated-review-a8-auditor)): `"review": true` on a workflow makes each run open its A5 and A6 steps to `upstream` and add an A8 step at the end that reads the whole board and posts `dedicated` verdicts on every gate decision and report, with the builders' rules but without reading their verdicts. A8 is never routed by A1 (`AgentSpec.routable=False`, also open to plugins). `GET /workflows` shows `review`.
- Commit gate ([docs/REVIEW.md](docs/REVIEW.md#commit-gate), migration `0013_approval_reason`): at the end of a reviewed run each gate review and report commits only if no reviewer challenges it and A8 verified every constraint that applies; otherwise it goes to the approval queue as `review_pending`, and `GET /approvals` shows the challenges with rationale and evidence and what nobody could check. A decision already queued keeps one approval. The outcome is saved with the run (`commit`). All nine gate conflicts of the 0.6.0 spike now reach a person; its controls ask nobody.
- Alternatives ([docs/REVIEW.md](docs/REVIEW.md#alternatives)): for every gate decision it challenges, A8 posts what a person could decide instead, worked out from the board without an LLM: pass on condition of A4's mitigation, add hours a week of a missing skill, or move the deadline to when A3's plan ends. A challenged decision needs at least one (`alternative` is reported missing otherwise), and the approval item shows them next to the challenges.
- Review in the dashboard ([docs/REVIEW.md](docs/REVIEW.md#in-the-dashboard)): held approvals show **Review pending** with the challenges, the posts they cite, the alternatives and what was not checked; the workflow page has a **Reads** column and, for a finished run, a **Board** card with each step's read mode, posts and verdicts and every decision committed or held; the editor sets **Reads** per step and **Review every run**. `GET /runs/{id}/board` adds `review` and `commit`; evidence in approval items names the agent and schema of each cited post.
- Review evaluation ([docs/REVIEW-EVAL.md](docs/REVIEW-EVAL.md), `ma-pmo eval --review`): 35 labelled cases (23 conflicts, 12 controls) under cumulative conditions after ArcticSwarm's Table 3, and the workload on the 20 demo scenarios. With the commit gate every gate conflict reaches a person with both sides attached, no control is held, and no LLM call is added; on the demo data review queues nothing new. Attribution of ArcticSwarm (arXiv:2609.01870, CC BY 4.0) in NOTICE, README, CITATION.cff `references` and docs/REVIEW.md.

### Changed
- **Every run is reviewed by default** (pre-registered criteria met, see the evaluation): `WorkflowSpec.review` defaults to true, so A5 and A6 read their upstream, an A8 step runs last and the commit gate decides what commits. `"review": false` opts a workflow out. Golden traces gain the A8 step and its review messages; nothing else in them changes.
- Alternatives are off by default (`MA_PMO_REVIEW_ALTERNATIVES=true` turns them on): the evaluation found they change nothing about what commits.
- README screenshots and demo GIF retaken; new ones show a decision held for review in the approval queue and a run's board.

### Fixed
- A run's graph was marked as an earlier version of its workflow whenever review had extended it; runs are now compared with the reviewed form of the current workflow.
- The audit-log times on the approvals and scenario pages were the UTC clock time; they are now local time in the UI language.
- The commit gate listed challenged constraints among those `missing` (nobody could check); it now lists only unchecked ones.
- `ma_pmo.__version__` had stayed at 0.4.0 since that release, so `ma-pmo --version`, the API and MCP server info, trace `service.version` and evaluation reports named the wrong version; it is now read from the installed package.
- A retried step that had already published a message got a new, unstored `message_id` back from `publish`; it now gets the stored one.

## [0.6.0] - 2026-11-08

### Changed
- README screenshots and demo GIF cover the new Workflows and Costs pages; `docs/capture_seed.py` makes the sample spend, budgets and recommendations they show, without calling any provider.
- A principal with no roles can no longer read: a custom authenticator that returned `Principal(subject)` without roles had read access to everything, and now has none unless it has a membership.

### Fixed
- The dashboard showed run, version and approval times as if UTC were local time (nine hours early in Asia/Seoul), in the browser's date format rather than the UI language's. Times are now read as UTC and shown in local time in the UI language.
- On phones the top bar was crowded: the page name now shortens when space runs out and the API status keeps its dot (the text stays for screen readers and as a tooltip).
- Dry runs threw away the LLM spend of their throwaway workspace and ignored budgets. Their spend is now kept in the workspace's ledger (`purpose: dry_run`) and the workspace's budgets apply.
- Allocating one portfolio erased every portfolio's plan. A3 now replaces only its own, and an unknown scope erases nothing.
- A person shared by two portfolios could be booked twice: hours planned elsewhere now count as busy.
- Allocation always started at 2026-W03 and could not cross a year. A portfolio can set `plan_start` (ISO week, also an optional `portfolio.csv` column); otherwise it starts from the current week. The sample portfolio keeps 2026-W03.

### Added
- Replay evaluator and model recommendations (Roadmap 6 complete, migration `0011_recommendations`): replay a workflow step on the fast model against the demo data, `N` runs a side, and compare step cost, valid-output rate and (for risk steps) risk accuracy with 95% bootstrap intervals; the verdict is recommended, not recommended or inconclusive. An approver's approval saves a draft with the change; nothing is published by itself. `ma-pmo replay`, `ma-pmo recommendation`, `/recommendations`, and a section on the Costs page.
- Per-step model routing: a workflow step with `"model_tier": "fast"` uses `LLM_MODEL_FAST` (until now configured but never used); everything else stays on `LLM_MODEL`. Chosen in the workflow editor's Model column, shown in the step table and graph; the ledger shows the effect by model. On Anthropic models the system prompt is marked cacheable (`LLM_PROMPT_CACHE`, on by default).
- Budgets (migration `0010_budgets`): a monthly and a per-run budget per workspace, each with a warning and a hard limit in USD. Past a warning people are told once (`budget.warning` event); past a hard limit agents stop calling the LLM and use their deterministic fallbacks, so the run still succeeds, and it is marked (`budget_fallback` on runs and results, a badge on the workflow view, a list on the Costs page). Set them on the Costs page, with `ma-pmo budget`, or `PUT /budgets/{month|run}` (admin).
- Cost ledger (Roadmap 6, migration `0009_llm_calls`): every LLM call is recorded with its run, step, agent, model, tokens (cache reads and writes kept apart) and USD, priced from a versioned table: your own (`MA_PMO_PRICE_TABLE`) or the one bundled with the pinned LiteLLM. An unknown price stays null and is counted as unpriced, never guessed. A **Costs** page and `GET /costs?by=model|agent|workflow|run|day` show it; `GET /runs/{id}/costs` per step. See [docs/COSTS.md](docs/COSTS.md).
- Workflow editor (Roadmap 5 complete): **Edit** on the workflow page opens a form to add, remove and reorder steps, choose what each waits for and set parameters, checked by the server's validator as you type with a live graph; required steps of the version in use are locked. **Dry run on demo data** (`POST /workflows/dry-run`) runs the draft in a throwaway workspace on the sample portfolio and erases it: no real data, approval or notification is touched, and trackers read the demo data even when Jira, GitHub or Linear is configured. Save a draft, then publish it from the Versions table. Phones stay read-only.
- Workflow versions (migration `0008_workflow_versions`, row-level security like the other tables): save a workflow as an immutable **draft**, then an `approver` or `admin` **publishes** it and it runs in that workspace. Every version stays readable (a Versions table on the workflow page, `GET /workflows/{id}/versions[/{v}]`), and each run records the version it used (`workflow_version` in `GET /runs`, shown in the run menu). One validator for the API (`POST /workflows/validate`, 422 with `detail.problems`), the CLI (`ma-pmo workflow validate | draft | versions | publish`) and the dashboard: unknown agents or categories, a gate step that is not required, and removing or changing a required step are rejected; publishing checks again. `/scenarios`, scenario runs and the MCP tool use the version in use.
- Live run overlay on the workflow view: pick a run (or **See it on the workflow** from a scenario trace) to colour each step done, running, awaiting approval, failed or not started, with errors and retries in the table; it refreshes every two seconds while the run is going. The graph is the workflow exactly as that run saved it, marked when it differs from today's. `GET /runs/{id}/workflow` returns it; `GET /runs` takes `workflow`.
- Workflow view (Roadmap 5, read-only): a **Workflows** page draws each workflow as stages that can run in parallel, with arrows to the steps that wait, required steps (gates) marked, the same steps as a table, keyboard focus on every step, and a menu instead of the list on phones. `GET /workflows` lists built-in and your own workflows (and files that failed to load); `GET /workflows/{id}` returns each step's resolved `needs` and `level`. No graph library is added.
- Dashboard workspace and portfolio switcher (sidebar). It lists only what the caller can enter, remembers the choice, and sends `X-Workspace` with every request; the dashboard's portfolio status, risks, allocations, plan, gate review and goals follow the chosen portfolio. New `GET /workspaces` (the caller's workspaces and roles there, no `X-Workspace` needed) and `GET /portfolios`; `GET /risks` takes `scope`.
- Postgres row-level security (migration `0007_row_level_security`): the database itself keeps workspaces apart, behind the API's filter. Each transaction tells Postgres its workspace; rows of other workspaces are invisible and cannot be written. It applies only to ordinary roles, so the compose file and Kubernetes manifests now run Postgres with a `postgres` admin and create `mapmo` as an ordinary role that owns the database ([deploy/README.md](deploy/README.md#postgres-roles), including how to move an existing database). CI runs the Postgres suite as such a role and runs the API image on the compose Postgres.
- Workspace memberships: what a caller may do is decided per workspace. A key role written `workspace/role` applies only there, and `ma-pmo workspace create | list | members | grant | revoke` keeps memberships in the database (migration `0006_memberships`). A caller with no role in a workspace gets the same 404 as for one that does not exist. Plain roles still apply everywhere, so existing keys keep working. `GET /auth/whoami` adds `workspace`.
- Workspace isolation: a request runs in the workspace named by `X-Workspace` (CLI, MCP and background work use `MA_PMO_WORKSPACE`), and every ORM query, join and subquery is filtered by it automatically; new rows land in it. Ids from another workspace are not found (`POST /approvals/{id}` now answers 404 for an unknown approval instead of 400). A test fills a second workspace and checks every table and GET route; a new table or route fails until it is covered.
- Workspaces in the schema (migration `0005_workspaces`): every row has a `workspace_id`, and portfolio, project, task, resource and knowledge ids are unique per workspace, with composite foreign keys so a row cannot point into another workspace. Existing data moves into the `default` workspace; nothing changes for a single workspace.
- `MA_PMO_DEFAULT_PORTFOLIO` names the portfolio used when a caller gives none; `GET /allocations` takes `scope`.

## [0.5.0] - 2026-11-07

### Changed
- One executor (`ma_pmo/core/executor.py`): scenarios and goals both compile a `WorkflowSpec` to a LangGraph graph. Steps follow `needs`, so independent steps run in parallel and joins wait. `/orchestrate` gains `pause_on_gate`, a `status` in its response, and resume after a crash. A run keeps the workflow it started with.
- The 20 lifecycle scenarios are data (`ma_pmo/fixtures/workflows.json`), validated as `WorkflowSpec`: unique steps, known dependencies, no cycles. Golden traces pin their results in both languages.
- Workers are declared once in `ma_pmo/agents/registry.py` (`AgentSpec`). Routing, the graph, scenarios and the orchestrator prompt read from it, and agents are built on first use.

### Fixed
- Postgres sessions are pinned to UTC; on a server in another time zone every timestamp was shifted (nine hours in Asia/Seoul), which distorted approval latency.
- The API image installs from `pyproject.toml` and stays on Python 3.11: 3.15 cannot build `tiktoken` in a slim image, and the hand-kept dependency list had missed `alembic`.

### Added
- Your own workflows: JSON files in `MA_PMO_WORKFLOWS_DIR` run like built-in scenarios, including plugin agents.
- Agent plugins ([docs/PLUGINS.md](docs/PLUGINS.md)): packages add worker agents through the `ma_pmo.agents` entry-point group, build on the stable `ma_pmo.sdk`, and check themselves with `assert_agent_contract`. `ma-pmo agents` and `GET /agents` list them; a plugin that cannot load is reported and skipped. Example package in `examples/agent-plugin`.
- Approvals can really stop a run: `POST /scenarios/{id}/run?pause_on_gate=true` waits at a gate (`waiting_approval`); approving resumes from the next step, rejecting cancels the run. The default is unchanged.
- Recovery: a run whose process died is marked `interrupted` and continues with `POST /runs/{id}/resume`. Finished steps are reused, a lease gives each run to one process, and retried steps cannot write the same message or KPI twice.
- Postgres is a first-class backend: `ma-pmo[postgres]` keeps LangGraph checkpoints in the same database, so they survive restarts; migrations take an advisory lock when replicas start together; the full test suite runs on Postgres 16 in CI.
- CI builds the API image and checks `/health`.
- Run records: every scenario and orchestrated goal is stored as a run with its agent steps (`GET /runs`, `GET /runs/{id}`, `run_id` in responses), and messages, approvals and KPI events link to their run. Behaviour is unchanged.
- Schema migrations (Alembic, shipped in the package): `ma-pmo db upgrade` and `ma-pmo db status`. New databases are created through migrations; databases from 0.4 and earlier are recognized and adopted with their data.

## [0.4.0] - 2026-11-05

### Added
- API authentication middleware ([docs/AUTH.md](docs/AUTH.md)): `MA_PMO_AUTH_MODE=off|api_key|custom` (default `off`), API keys with roles `viewer`, `operator`, `approver`, `admin`, a route policy, a pluggable authenticator for SSO/OIDC or proxy headers, and `GET /auth/whoami`.
- The dashboard sends `NEXT_PUBLIC_API_KEY` as `X-API-Key` when set.
- GitHub and Linear trackers ([docs/INTEGRATIONS.md](docs/INTEGRATIONS.md#github)): `MA_PMO_INTEGRATIONS=github` (`GITHUB_REPOS`, optional `GITHUB_TOKEN`) or `linear` (`LINEAR_API_KEY`, `LINEAR_TEAM_KEYS`). Jira, GitHub and Linear now share one set of project rules (`ma_pmo/integrations/mapping.py`).
- Vector search for A7 ([docs/INTEGRATIONS.md](docs/INTEGRATIONS.md#vector-search-for-lessons-learned-a7)): `MA_PMO_RETRIEVER=vector` with offline character n-gram vectors, or any LiteLLM embedding model via `MA_PMO_EMBEDDING_MODEL`; falls back to lexical search when the model is unreachable. `ma-pmo eval --retrieval` reports recall@k and MRR on 14 labeled English/Korean queries (lexical MRR 0.774 → vector 0.964). Lexical search stays the default.
- Resource calendars for A3 ([docs/INTEGRATIONS.md](docs/INTEGRATIONS.md#resource-calendars-ics)): `MA_PMO_CALENDAR_DIR` with one `<resource_id>.ics` per person; busy hours (Mon–Fri, max 8 h/day, all-day events block the day, free/cancelled ignored) come off weekly capacity before allocation, and utilization is measured against the hours people actually had. Replaces the `NotImplementedError` stub; unchanged results when not configured.
- Confidence calibration of the HITL gate (`ma_pmo/eval/calibration.py`): ECE, Brier score, reliability bins and distinct confidence values from A4 risk alerts (against risk labels) and resolved approvals, plus a threshold what-if table. Shown by `ma-pmo eval`, `GET /eval` (`calibration`) and report section 4. Messages flagged `human_gate_required` count as reviewed at every threshold.
- OpenTelemetry tracing ([infra/otel](infra/otel/README.md)), extra `ma-pmo[otel]`, off unless `OTEL_ENABLED=true`: one trace per scenario run (`invoke_workflow` → `invoke_agent` → `chat`) with GenAI semantic-convention attributes, failed LLM calls recorded as errors, and deterministic fallbacks marked (`ma_pmo.fallback`). Jaeger compose file for local viewing.
- MCP server ([docs/MCP.md](docs/MCP.md)): `ma-pmo mcp` (stdio, extra `ma-pmo[mcp]`) with eight tools — portfolio status, CPM schedule, risks, pending approvals, scenarios, scenario runs, H1–H5 verdicts, lessons learned. Approving is not a tool.

### Added (course)
- Course: lecture 8 "Operating agents: identity, traces, calibration" (EN/KO); Lab 5 "Write an MCP tool" (needs the `mcp` extra) and Lab 6 "Calibrate the approval gate" with starters, solutions and checks; lectures 3, 4, 5 and 7 point at tracing, authentication, calibration, retrieval quality, the new trackers and MCP.

### Changed
- Dashboard: Evaluation shows confidence calibration (with the threshold table) and A7 search quality; Integrations shows platform status (auth, tracing, search, calendars, MCP) and the real environment variable names to set; the top bar warns when API auth is off. New endpoints `GET /system` and `GET /eval/retrieval`. README screenshots and demo GIF updated.
- `GET /eval` populates KPIs only on an empty database by default, so opening the Evaluation page no longer queues a new approval each time.

### Security
- With auth on, the approver recorded on a HITL decision is the authenticated user; the `approver` in the request body is ignored.

## [0.3.0] - 2026-11-05

### Added
- Course "Learn harness engineering with MA-PMO" ([docs/learn](docs/learn/README.md)): seven lectures in English and Korean, four labs (notifier plugin, dataset repair, ablation experiment, custom tracker) with starter files, reference solutions and automatic checks.
- `ma-pmo learn list | scenarios | start N | check N` (`--solution` to copy or check the reference solution).
- CI test that every lab solution passes and every untouched starter fails.
- `AGENTS.md`: repository conventions for contributors and AI coding tools.

## [0.2.0] - 2026-11-04

### Added
- Pluggable integrations (`ma_pmo/integrations/`): Slack and generic webhook notifiers, a Jira Cloud tracker, and a `ma_pmo.integrations` entry-point group for third-party plugins. Enabled with `MA_PMO_INTEGRATIONS`; see [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md).
- Integration events: `approval.requested`, `approval.resolved`, `risk.detected`, `gate.failed`, `report.generated`.
- `GET /integrations` and `POST /integrations/{name}/test`.
- Smoke and regression test suites (`make test-smoke`, `make test-regression`), run as separate CI steps.

- Evaluation template generator:
  - data template: `ma-pmo template data` writes fill-in CSV/JSON files with a bilingual guide; `ma-pmo template validate` checks them line by line; `ma-pmo eval --data` runs H1–H5 on them in an isolated database.
  - report template: `ma-pmo template report --format md|html` and `GET /eval/report` turn H1–H5 results into a report with verdicts, KPIs and limitations (English/Korean).
  - experiment template: `ma-pmo harness new` scaffolds an experiment and its test; experiments are discovered automatically.
  - `GET /templates/data.zip`, `POST /templates/validate`; `GET /eval` now includes a verdict summary.

- Admin-style dashboard: grouped sidebar navigation with a pending-approvals badge, top bar with API status and language switch, mobile menu, light/dark themes, and new **Evaluation** (verdicts, report, data template download and validation) and **Integrations** (status, test send) pages.

### Security
- `POST /templates/validate` builds extraction paths from known template file names only, never from archive entry names.

### Changed
- Agents, the API and the evaluation harness read portfolio data from the configured tracker (falls back to the demo data).
- Dashboard, Scenarios (category tabs) and Approvals (table with inline actions) rebuilt on shared admin components; README screenshots and demo GIF updated.
- Releases are published from the GitHub Releases page; the workflow then uploads to PyPI and attaches the build files.

## [0.1.0] - 2026-10-29

First public release.

### Added
- Seven operational agents: A1 Orchestrator, A2 Planning (CPM), A3 Resources, A4 Risk, A5 Reporting, A6 Governance (stage gates G1–G4), A7 Knowledge (RAG with mandatory citations).
- Offline operation: deterministic fallbacks for every LLM step, so the full pipeline runs without an API key. LLM path through LiteLLM (Anthropic or local Ollama).
- Structured `.v1` message protocol with an append-only audit log and a human-in-the-loop approval queue.
- Five-axis KPI telemetry (time, resource, delivery, risk, cost), an H1–H5 evaluation harness and an experiment harness with ablations.
- 20 lifecycle scenarios with a four-phase trace (plan → execute → complete → insight) and paper-ready Markdown export.
- English/Korean support across the dashboard (language toggle), API responses (`?lang=`, `Accept-Language`), reports and LLM output (`MA_PMO_LANG`). Lessons-learned corpus in both languages.
- Next.js dashboard with KPIs, charts, scenarios and the approval queue.
- `ma-pmo` command-line tool (`init-db`, `serve`, `eval`, `harness`) and PyPI packaging.
- Docker Compose and Kubernetes manifests.
- Dual licensing (AGPL-3.0-or-later + commercial), trademark policy, citation metadata and community files.

### Changed
- Python modules now live in the `ma_pmo` package (`ma_pmo.core`, `ma_pmo.agents`, …) instead of top-level packages.
- Gate IDs are now `G1-initiation`, `G2-planning`, `G3-execution`, `G4-closure`. The previous Korean IDs are still accepted.

### Fixed
- Progress bars on the dashboard did not render their fill.

[Unreleased]: https://github.com/ma-pmo/ma-pmo-ext/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/ma-pmo/ma-pmo-ext/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.15.0...v1.0.0
[1.0.0rc2]: https://github.com/ma-pmo/ma-pmo-ext/compare/v1.0.0rc1...v1.0.0rc2
[1.0.0rc1]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.15.0...v1.0.0rc1
[0.15.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/ma-pmo/ma-pmo-ext/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/ma-pmo/ma-pmo-ext/releases/tag/v0.1.0

---

## 변경 내역 (한국어)

### [Unreleased]

- 보안: 의존성 업데이트. litellm 1.101.3은 GHSA-237m-2qxv-ww7c를 막습니다(LiteLLM 프록시의 시맨틱 캐시에 저장된 답이 다른 테넌트에게 전달될 수 있던 문제). MA-PMO는 LiteLLM을 라이브러리로만 부르고 이 캐시를 쓰지 않습니다. 대시보드는 next 16.5.3, react·react-dom 19.3.1, playwright-core 1.66.1, @types/react 19.3.4(뒤의 둘은 개발용).

### [1.1.0] - 2026-12-28

대시보드를 새로 만들고 언어 두 개를 더한 릴리스입니다. 메뉴 18개가 화면 5개로 줄었고, 같은 문제에 대한 요청은 결정 하나로 묶이며, 중국어 간체와 일본어로도 쓸 수 있습니다. 1.0의 REST API, 명령, 설정은 그대로 동작합니다. 이번 버전은 기능을 더하기만 하고 데이터베이스는 바뀌지 않습니다.

- 추가: README, CITATION.cff, 패키지 링크에 **DOI** [10.5281/zenodo.25689774](https://doi.org/10.5281/zenodo.25689774)를 넣었습니다. 1.0.1부터 릴리스가 Zenodo에 보관됩니다.
- 추가: **오늘 화면**([docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md)). 같은 문제에 대한 승인 요청을 프로젝트마다 결정 하나로 묶고, 에이전트가 확인한 것, 의견이 갈린 곳, 답하는 곳을 한 화면에 둡니다. `GET /cases`로도 받을 수 있습니다.
- 추가: **`POST /approvals/{id}`의 `close_repeats`**. 가장 최근 요청을 결정하면 같은 것을 물은 앞선 요청이 `superseded`로 함께 닫힙니다. 더 무거운 사유가 있거나 멈춘 실행이 기다리는 요청은 남습니다.
- 추가: **재촉**. `POST /commitments/{id}/remind`로 약속을 지켜야 할 사람에게 알림 채널로 알립니다(`commitment.reminder`).
- 추가: 대시보드, API 응답, 보고서, CLI, LLM 출력에 **중국어 간체와 일본어**(`?lang=zh`, `?lang=ja`, `MA_PMO_LANG`). 오른쪽 위에 언어 메뉴가 있고 README도 두 언어로 있습니다. 문구는 아직 원어민 검토를 받지 않았습니다. 교육 과정 실습, 논문 실험, 나머지 문서는 영어와 한국어만 있습니다.
- 추가: **교훈 검색이 중국어와 일본어를 읽고**, 데모 교훈이 네 언어로 있습니다.
- 추가: **가드레일이 중국어와 일본어를 읽습니다.** 글에 숨은 지시(`injection_check`), 중국 신분증·휴대전화 번호와 일본 마이넘버(`pii_mask`)입니다. 새 규칙은 규칙과 함께 쓴 문장으로만 확인했고 별도 평가는 하지 않았습니다.
- 변경: **대시보드 메뉴 18개를 화면 5개로 줄였습니다.** 오늘, 프로젝트, 에이전트, 기록, 설정이고 위쪽 막대에 있습니다. 에이전트는 하는 일로 부릅니다. 모든 화면의 주소는 그대로이고, 전 첫 화면은 `/?view=pmo`에 있습니다.
- 변경: **드롭다운, 날짜 입력, 확인 창을 직접 만들었습니다.** 어느 브라우저에서나 같게 보이고 키보드로도 쓸 수 있습니다. 버튼 배치는 모든 화면에서 같은 규칙을 따릅니다. 카드마다 주 버튼 하나, 내려받기와 드문 동작은 메뉴로, 긴 목록은 나눠서 보여 줍니다.
- 수정: LLM 보고서 문장을 수치와 대조할 때 한국어·중국어·일본어 낱말에 붙은 숫자("진척20%")와 전각 숫자를 보지 못하던 문제.
- 수정: 화면의 다른 곳에서 정지하거나 다시 시작해도 위쪽 정지 버튼이 바뀌지 않던 문제.

### [1.0.1] - 2026-12-27

라이선스 조건과 인용을 다듬은 릴리스입니다. 에이전트, API, 명령은 1.0.0과 똑같이 동작합니다. 추가 조항이 적용되는 첫 버전입니다.

- 추가: **AGPL 제7조 추가 조항**([ADDITIONAL_TERMS.md](ADDITIONAL_TERMS.md)). 저작권 고지와 저작자 표시를 보존하고, 수정한 버전은 수정했다고 표시하며 출처를 속이지 않아야 합니다. 저작자 이름을 홍보에 쓸 수 없고 상표권은 주지 않습니다. 라이선스는 그대로 AGPL-3.0-or-later 또는 상용입니다. 1.0.0까지의 버전에는 공개 당시의 조건이 적용됩니다.
- 추가: **모든 소스 파일의 라이선스 머리말**. `tests/test_license_headers.py`가 확인합니다.
- 추가: **대시보드와 API 문서의 법적 고지**와 소스 코드 링크. 수정한 버전을 운영하면 `MA_PMO_SOURCE_URL`로 자신의 저장소를 가리키게 합니다(AGPL 제13조).
- 추가: **인용**. README에 BibTeX를, 저장소에 Zenodo 메타데이터(`.zenodo.json`)를 넣어 릴리스를 DOI와 함께 보관할 수 있습니다.
- 변경: 패키지와 API 이미지에 LICENSE, NOTICE, 추가 조항이 들어가고, 패키지 메타데이터는 SPDX 라이선스 표기를 씁니다.

### [1.0.0] - 2026-12-16

MA-PMO 1.0입니다. Jira, Linear, GitHub 위에서 동작하는 검증된 결정 계층이며, 자체 설치형(PyPI, Docker 이미지, Kubernetes 매니페스트)으로 AGPL 또는 상용 라이선스로 씁니다. 코드는 1.0.0rc2와 같습니다. 이 릴리스부터 REST API, 명령, 설정, 플러그인 SDK, MCP 도구, 데이터베이스 업그레이드를 1.x 동안 지킵니다([docs/STABILITY.ko.md](docs/STABILITY.ko.md)). 여러 팀이 함께 쓰는 방법은 [docs/MULTI-TEAM.ko.md](docs/MULTI-TEAM.ko.md)에 있습니다. 0.15.0 이후 바뀐 점은 아래 1.0.0rc1과 1.0.0rc2에 있습니다.

- 변경: 개발 상태를 Production/Stable로 바꿨습니다.

### [1.0.0rc2] - 2026-12-16

두 번째 후보판입니다. 패키지는 PyPI에 올라간 1.0.0rc1과 같습니다. rc1의 컨테이너 이미지는 이미지 태그를 SemVer로 읽어 `1.0.0rc1`을 거부하는 바람에 올라가지 못했습니다.

- 수정: **후보판 이미지**. 릴리스 작업이 태그를 패키지 버전 방식인 PEP 440으로 읽습니다. `vX.Y.Z` 릴리스는 여전히 이미지 태그 `X.Y.Z`, `X.Y`, `latest`를 받고, `v1.0.0rc2` 같은 후보판은 `1.0.0rc2`만 받습니다.

### [1.0.0rc1] - 2026-12-16

1.0.0의 후보판입니다. 기능은 0.15.0과 같고, 1.0이 하는 안정성 약속이 더해졌습니다. MA-PMO 1.0은 자체 설치형(PyPI, Docker 이미지, Kubernetes 매니페스트)이며 AGPL 또는 상용 라이선스로 씁니다. 이 후보판에서 고칠 것이 나오지 않으면 1.0.0은 버전만 바꾼 같은 코드입니다.

- 추가: **1.x에서 지키는 것**([docs/STABILITY.ko.md](docs/STABILITY.ko.md)). 1.0.0부터 REST API, `ma-pmo` 명령(`benchmark`, `learn` 제외), 환경 변수, 플러그인 SDK와 진입점 그룹, MCP 도구, 데이터베이스 업그레이드를 메이저 버전 안에서 지킵니다. 지키지 않는 것, 사용 중단 절차, 수정을 받는 릴리스도 적었습니다. `tests/test_public_surface.py`가 `tests/data/public-surface.json`(REST 작업 103개, 명령 43개, 변수 67개, MCP 도구 9개)과 비교해 기록된 것이 사라지거나 새 필수 필드가 생기면 실패합니다. `ma_pmo.cli.build_parser()`가 명령줄 파서를 돌려줍니다.
- 변경: **지원 버전**([SECURITY.md](SECURITY.md)). 보안 수정은 가장 최근의 1.x 마이너 릴리스에 들어갑니다.

### [0.15.0] - 2026-12-15

로드맵 14, 15, 17, 18을 마쳤고 로드맵 16은 첫 측정을 했습니다. 결정마다 평가 패널 하나와 대안마다 위험이 붙고, 실행마다 검증 보고서, 일관성 지문, 실패한 단계의 복구가 생겼습니다. 조직은 OIDC로 로그인하고, 모든 워크스페이스를 한 화면에서 관리하고, 워크스페이스별 사용량을 보고, 감사 기록의 보관 기간을 정할 수 있습니다. 측정했지만 채택하지 않은 결과 세 가지(결정별 결합 신뢰도, 몬테카를로 일정 예측, 릴리스 안 인과 효과)는 평가로 남겨 둡니다.

- 추가: **여러 팀 운영 안내**([docs/MULTI-TEAM.ko.md](docs/MULTI-TEAM.ko.md), 로드맵 18 4단계). 행 수준 보안을 켠 Postgres, OIDC 로그인과 역할 연결, 워크스페이스와 멤버, 워크스페이스별 예산과 정책, 사용량과 보관 기간, 증거 묶음을 조직이 설정하는 순서대로 한 문서에 모으고, 운영 방식마다 맞는 라이선스를 정리했습니다(COMMERCIAL_LICENSE.md, README, AUTH, 배포 안내에서 연결). README의 인증 절은 이제 내장 OIDC 모드를 소개합니다.
- 추가: **워크스페이스별 사용량과 감사 기록 보관 기간**([docs/AUTH.ko.md](docs/AUTH.ko.md#사용량과-비용), 로드맵 18 3단계). 조직 관리 화면에서 워크스페이스마다 월별로 실행과 LLM 호출 지출을 봅니다. 드라이런과 리플레이의 지출은 따로 세고, CSV로 내려받습니다(`GET /org/usage`). 워크스페이스마다 가드레일 기록, 알림 기록, 비용 장부를 얼마나 보관할지 정합니다([보관 기간](docs/AUTH.ko.md#보관-기간)). 기본값은 아무것도 지우지 않는 것이고, 기간은 최소 180일이며, 결정 기록, 승인, 정책 버전, 실행 기록은 지우지 않습니다. 기간은 정책의 일부(`GET/PUT /retention`)이고, 지우기는 따로 실행합니다(`POST /retention/apply`는 `dry_run=false`가 아니면 세기만 함, 또는 `ma-pmo retention apply --yes`). 지울 때 건수와 함께 `retention` 기록이 남습니다.
- 추가: **조직 관리 화면**([docs/AUTH.ko.md](docs/AUTH.ko.md#조직-관리-화면), 로드맵 18 2단계). **관리 → 조직 관리**에서 워크스페이스마다 멤버, 관리자, 이번 달 지출과 한도, 정책 버전, 정지 스위치를 보고, 역할이 어디서 오는지(OIDC 그룹 맵이나 API 키 이름, 키는 보여 주지 않음)도 봅니다. 조직 관리자는 워크스페이스를 만들고, 조직 관리자와 그 워크스페이스의 관리자는 멤버를 부여하고 회수합니다. 바꿀 때마다 결정 기록에 `membership` 기록이 남습니다. 새 API: `GET /org`, `GET/POST /org/workspaces`, `GET/POST/DELETE /org/workspaces/{id}/members`.
- 추가: **OIDC 로그인**([docs/AUTH.ko.md](docs/AUTH.ko.md#oidc-로그인), 로드맵 18 1단계). `MA_PMO_AUTH_MODE=oidc`이면 조직의 ID 공급자에서 대시보드에 로그인합니다(PKCE를 쓰는 authorization code, 대시보드에 client secret 없음). API는 issuer가 공개한 키로 ID 토큰을 확인하고 `MA_PMO_OIDC_ROLE_MAP`으로 그룹을 역할에 연결합니다(`group=role`, 한 워크스페이스는 `workspace/role`). 새로 생긴 것: `GET /auth/config`, `oidc` 추가 패키지(PyJWT), 로그인 카드, 로그아웃, "권한 없음" 카드. Keycloak 24(RS256)와 node `oidc-provider` 8(ES256)로 시험했습니다.
- 추가: **결정 평가의 평가, 채택하지 않음**([docs/ASSESS-EVAL.ko.md](docs/ASSESS-EVAL.ko.md), 로드맵 14 1단계). `ma-pmo eval --assessment`가 결정에 붙은 판단(제안자, 빌더, 전담 검토자)을 각각 보정하고 패턴 표로 합칩니다. 검토 평가 사례에서 나온 라벨 결정 70개에서 사례 하나씩 떼어 놓고, 실행 전에 커밋한 기준으로 쟀습니다. 충돌은 여전히 사람에게 가고(100%), 대조군은 보류되지 않으며, 확정된 결정 모두에 근거와 종합 신뢰도가 붙습니다. 하지만 종합 신뢰도의 ECE(0.044)가 제안자(0.028)보다 높습니다. 제안자 신뢰도는 보정되어 있지만 아무것도 가르지 않습니다. 그래서 API에 넣지 않습니다. 코드와 평가는 남기며, 2차에는 가르는 힘을 보상하는 기준과 새 라벨 결정이 필요합니다.
- 추가: **대안별 위험**([docs/ALT-RISK-EVAL.ko.md](docs/ALT-RISK-EVAL.ko.md), 로드맵 14 2단계). 검토 대안에 프로젝트의 열린 태스크가 마감까지 끝나지 않을 평균 확률을 지금 값으로, 마감을 옮기는 대안이면 골랐을 때 값도 붙입니다. 새 `ma-pmo benchmark fit-a4 --offsets`(릴리스마다 7~42일 전 행으로 맞춰 마감이 점수에 영향을 줌)로 맞춘 A4의 학습된 점수기에서 나오며, 평가는 `ma-pmo benchmark alt-risk`입니다. 실행 전에 정한 여섯 기준이 모두 통과했습니다. 지금 마감에서 PR-AUC 0.961, ECE 0.047, 마감을 옮기면 점수가 내려감, 늦춘 날짜까지 끝났는지에 대해 ROC-AUC 0.83, ECE 0.033 이하, 검토 평가 그대로, 모든 대안에 숫자나 이유가 있음. 변화 폭은 실제의 절반쯤입니다(28일에서 −0.044 대 −0.087). 인력 추가와 완화 조치 조건부 통과에는 데이터로 확인할 근거가 없어 숫자가 없습니다. 대안과 점수기를 모두 켰을 때만 보입니다.
- 추가: **결정 평가 2차, 채택하지 않음**([docs/ASSESS-EVAL.ko.md](docs/ASSESS-EVAL.ko.md)). `ma-pmo eval --assessment --replay DATA`가 공개 Jira 시험 릴리스 711개에 실제로 일어난 일로 게이트와 보고서에 라벨을 붙입니다(표는 앞선 70% 릴리스로 맞춤). 계획은 실행 전에 머지했습니다. 종합 신뢰도는 제안자와 정확히 같습니다(Brier 둘 다 0.1102). 릴리스에서 검토자가 통과하는 게이트에는 모두 이의를 걸고 실패하는 게이트는 모두 확인해서, 판정에 게이트 자신의 결정에 없는 정보가 없기 때문입니다. 이의는 방향이 맞지만(이의가 붙은 통과 게이트는 227개 중 56개만 맞음) 합칠 것이 없으므로 여전히 내보내지 않습니다.
- 추가: **평가 패널**([docs/PANEL-EVAL.ko.md](docs/PANEL-EVAL.ko.md), 로드맵 14 3단계). 결정마다 패널 하나에 누가 어떻게 판단했는지, 무엇에 근거했고 인용된 메시지와 교훈을 찾았는지, 충돌, 대안과 그 위험, 아무도 확인하지 못한 것, 누가 결정했는지를 모았습니다. 결정 기록 화면, 승인 카드의 버튼 뒤, `GET /decisions/{id}/assessment`에 있고, 승인 대기 항목에 `decision_id`가 붙습니다. 보고서에서는 검토가 보류한 항목에 이의가 제기된 제약과 제시된 대안, 그 위험을 씁니다. 평가를 통과한 확신도가 없으므로 자체 확신도는 보여 주지 않습니다. `ma-pmo eval --panel`이 실행 전에 정한 기준 8개로 모든 시나리오와 검토 사례(기록 221개)를 확인했고, 모두 통과했습니다.
- 추가: **실행별 검증 보고서**([docs/VERIFY-EVAL.ko.md](docs/VERIFY-EVAL.ko.md), 로드맵 15 1단계). `GET /runs/{id}/verification`과 `ma-pmo verify RUN`이 한 실행의 검사가 찾은 것을 문서 하나로 모읍니다. 단계마다 어떻게 끝났는지, 메시지가 인용한 항목이 모두 있는지, 가드레일 결과와 정책 버전, 허용 범위 예외, 커밋 게이트가 확정·보류한 것, 결정 기록입니다. 부분마다 살펴볼 것을 적습니다. 증거 묶음에는 실행마다 한 줄이 들어갑니다. `ma-pmo eval --verify`가 실행 전에 정한 기준 6개로 확인했습니다. 실행 55개 모두 보고서가 테이블과 맞았고, 내장 시나리오 뒤에 심은 결함 120개(없는 메시지·교훈·트래커 필드, 막거나 관찰만 한 가드레일, 실패한 단계)를 모두 맞는 부분에서만 짚었습니다.
- 추가: **다시 실행했을 때의 일관성**([docs/CONSISTENCY-EVAL.ko.md](docs/CONSISTENCY-EVAL.ko.md), 로드맵 15 2단계). 시나리오 실행마다 입력 지문(워크플로, 정책 버전, 교훈, 트래커의 포트폴리오 상태, 에이전트가 읽는 작업 공간 이력)과 출력 지문(메시지와 커밋 결과, id와 시각은 바꿈)을 남깁니다. 검증 보고서에 일관성 부분이 생겨 같은 입력의 이전 실행을 적고, 결정적 실행인데 출력이 달랐으면 짚습니다. `ma-pmo eval --consistency`가 실행 전에 정한 기준 7개로 확인했습니다. 1차에서는 평가 코드가 검토 사례의 입력을 실행 뒤에 재서 하나가 통과하지 못했고, 평가 코드를 고친 2차에서 모두 통과했습니다. 새 작업 공간 재실행 55쌍이 입력과 출력 모두 같았고, 심은 입력·출력 변경은 모두 지문을 바꿨습니다. 같은 작업 공간 재실행 20쌍 중 입력이 같은 것은 2쌍뿐입니다. 실행이 대개 보고서나 승인을 남기기 때문입니다.
- 추가: **실패한 단계에서 회복하기**([docs/RECOVERY-EVAL.ko.md](docs/RECOVERY-EVAL.ko.md), 로드맵 15 3단계). 일시적인 오류(시간 초과, 연결 오류, `runs.Transient`)로 실패한 단계는 `MA_PMO_STEP_RETRIES`번까지(기본 2번) 다시 돌고, 다른 오류는 다시 돌지 않습니다. 실패한 시도는 쓴 곳들이 남긴 기록장을 따라 먼저 모두 되돌립니다. 메시지는 되돌렸다고 표시되어 보드와 실행 출력에서 빠지고, 승인은 철회되고, KPI·위험·보고서 행은 지워지고, 바꾼 자원 배분은 원래대로 돌아갑니다. 실패한 시도마다 `recovery` 결정 기록이 남고 검증 보고서에 나옵니다. 실패한 실행도 이제 이어서 돌릴 수 있습니다(`ma-pmo resume RUN`). `ma-pmo eval --recovery`가 내장 시나리오마다 첫 단계와 마지막 단계에 결함 다섯 가지를 심었고(사례 200개), 실행 전에 정한 기준 일곱 개가 첫 실행에서 모두 통과했습니다.
- 채택 안 함: **확률 일정**([docs/SCHEDULE-EVAL.ko.md](docs/SCHEDULE-EVAL.ko.md), 로드맵 16 1단계). 몬테카를로 번업(10,000번, 실행마다 지난 릴리스 하나의 상태별 작업 소요 프로필을 뽑고, 작업은 자신을 막는 작업을 기다림)으로 마감까지 끝날 열린 작업 수를 예측합니다. 공개 Jira 벤치마크에서 1차는 P50이 너무 낙관적이었고(P50 안 37.6%, 목표 40–60%), 학습 릴리스만으로 고른 최근 200개 프로필은 가운데를 맞췄지만 P80이 너무 조심스러워졌습니다(86.8%, 목표 75–85%). 제품에는 보이지 않고, `ma-pmo benchmark schedule DATA`로 측정만 남깁니다.
- 추가: **릴리스 안에서 본 인과 효과, 설계만**([docs/CAUSAL-WITHIN-EVAL.ko.md](docs/CAUSAL-WITHIN-EVAL.ko.md), 로드맵 17 1단계). 첫 인과 평가의 위약 검사는 릴리스 전체가 함께 밀리기 때문에 실패했습니다. 이 설계는 이슈를 같은 릴리스 안에서만 비교하고(릴리스 고정효과 선형 확률 모형, 릴리스로 묶은 표준오차), 같은 다섯 검사를 이에 맞게 다시 씁니다. 기준과 `ma-pmo benchmark causal-within`은 어떤 추정보다 먼저 커밋했고, 추정은 2단계입니다.
- 뒷받침 안 됨: **릴리스 안에서 본 인과 효과**([docs/CAUSAL-WITHIN-EVAL.ko.md](docs/CAUSAL-WITHIN-EVAL.ko.md), 로드맵 17 2단계). #175에서 머지한 설계를 한 번 돌렸습니다. 릴리스 안 비교로 위약이 내려갔지만(시작 안 함 +4.3에서 +0.1, 담당자 없음 +1.6에서 +0.6), 세 처치 모두 겹침에서 실패했고(처치가 섞인 릴리스의 이슈가 약 70%, 기준 90%), 시작 안 함은 균형도 실패했으며, 담당자 없음의 위약 구간은 0을 포함하지 않았습니다. 뒷받침된 효과가 없어 A4 경보는 행동을 제안하지 않고, 제품에 들어가는 것도 없습니다.

### [0.14.0] - 2026-12-13

로드맵 13을 마쳤습니다. 프로젝트 화면이 진행 중인 스프린트를 예측합니다. 끝날 때 태스크가 몇 개 끝나 있을지를 측정한 구간과 함께 보여 주고, 열린 태스크마다 확률과 이유를 붙입니다. 모델은 공개 Jira 데이터셋의 스프린트 5,117개에서 미리 정한 기준으로 평가해 채택했으며, `MA_PMO_SPRINT_MODEL`을 정해야 켜집니다. 트래커에 기록된 작업 시간으로 시간 단위 획득 가치 비용(CPI, EAC, VAC, TCPI)도 보여 주며, 시작한 태스크 모두에 작업 시간이 있을 때만 계산합니다.

- 추가: **스프린트 납기 평가**([docs/SPRINT-EVAL.ko.md](docs/SPRINT-EVAL.ko.md), 로드맵 13 3단계). `ma-pmo benchmark prepare-sprints`가 Public Jira Dataset의 닫힌 스프린트를 뽑고(이름과 목표는 읽지 않음), `ma-pmo benchmark sprint`가 스프린트의 0, 25, 50, 75% 지점에서 열린 태스크마다 스프린트가 닫힐 때 완료될 확률을 잽니다. 특징은 트래커가 스프린트에 대해 돌려주는 값에서 나오며(`agents/sprint_features.py`), 제품이 쓸 코드와 같습니다. 기준은 실행 전에 커밋했습니다. 시험 스프린트 1,536개에서 포레스트가 모든 지점에서 보드의 과거 완료율보다 낫고(시작 때 PR-AUC 0.612 대 0.443, 차이의 구간 [+0.156, +0.182]), ECE는 0.022~0.029, 스프린트별 예상 완료 비율의 오차는 0.13~0.15로 0.22~0.34보다 작습니다. 모든 기준을 넘어 제품 작업이 이어집니다.
- 추가: **프로젝트 화면의 스프린트 예측**([docs/SPRINT-EVAL.ko.md](docs/SPRINT-EVAL.ko.md#모델-쓰기), 로드맵 13 3단계). `MA_PMO_SPRINT_MODEL`에 `ma-pmo benchmark fit-sprint`로 만든 파일을 정하면, 프로젝트 화면이 진행 중인 Jira 스프린트의 예상 완료 수와 시험 스프린트로 잰 구간, 열린 태스크마다 끝날 확률과 그 확률을 가장 많이 움직인 특징 세 가지를 보여 줍니다. Jira 커넥터가 Agile API로 스프린트를 읽습니다(`get_active_sprint`). `GET /projects/{id}/sprint`. 보여 주기만 하며 결정이나 경보를 바꾸지 않습니다.
- 추가: **시간 단위 획득 가치로 본 비용**([docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md#비용), 로드맵 13 4단계). 프로젝트 화면이 트래커에 기록된 작업 시간으로 BAC, EV, AC, CPI, EAC(지금까지의 효율로, 그리고 남은 일이 계획대로 갈 때), VAC, TCPI를 보여 줍니다. 시작한 태스크 모두에 작업 시간이 있을 때만 계산하고, 아니면 기록 없이 시작한 태스크를 보여 줍니다. Jira 커넥터는 같은 요청에서 소요 시간을 읽고, 태스크에 `actual_hours`가 생겼으며(마이그레이션 `0024_task_actual_hours`), 데모 데이터는 대부분의 태스크에 작업 시간을 기록해 둡니다. 예측이 아니라 계산이며, 비용 초과 예측은 비용이 담긴 공개 데이터셋을 기다립니다.

### [0.13.0] - 2026-12-12

A4가 위험마다 지연 확률을 측정한 구간과 이유와 함께 개요, 프로젝트, RAID 로그에 보여 주고, 학습한 지연 점수기를 켤 수 있습니다. 공개 읽기 전용 데모가 Hugging Face에서 돌고, 대시보드는 보안 수정 때문에 Next 16으로 올렸으며, 처음 실행에 키가 필요 없습니다. `make`가 uv 환경을 쓰고 Compose는 공개 이미지로 오프라인으로 시작합니다. 정책 갱신 평가와 예측 평가를 돌렸지만, 점검 후 갱신도 학습한 점수기도 미리 정한 기준을 모두 넘지 못해 A4의 보정 표가 기본으로 남습니다.

- 보안: **대시보드를 Next 16으로 올림**(`apps/web`). Next 14.2.35 → 16.5.1, React 18 → 19.2.9. Next 14에는 14.x에서 고쳐지지 않는 보안 권고가 남아 있었습니다. 인증 없이 이미지 최적화 API로 원격 코드를 실행할 수 있는 문제(GHSA-2464-fhr4-w9xw, GHSA-2xp9-vwfh-vxw4), SSRF, 서비스 거부가 그것입니다. 이제 `npm audit`에 나오는 항목이 없습니다. 화면과 동작은 그대로입니다. 레이아웃 점검을 통과했고, 같은 데모 데이터로 두 버전의 스크린샷을 찍어 보니 데이터 말고는 다른 곳이 없습니다. Next 16에서 `next lint`가 없어졌고 대시보드에는 ESLint 설정이 없어 `lint` 스크립트를 뺐습니다.
- 추가: **화면에 보이는 지연 확률**([docs/PREDICT-EVAL.ko.md](docs/PREDICT-EVAL.ko.md#화면에-보이는-것-로드맵-13-2단계), 로드맵 13 2단계). A4가 저장하는 위험마다 확률, 측정한 95% 구간, 이유가 붙고(마이그레이션 `0023_risk_assessment`), 개요, 프로젝트 목록과 화면, RAID 로그에 보입니다. 보정 표를 쓰면 이유는 경보가 기댄 태스크 종류이고, 학습 모델을 쓰면 점수를 가장 많이 움직인 특징 세 개입니다(Saabas 분해, 합하면 점수와 정확히 같습니다). `fit-a4`는 시험 구간에서 점수 10분위마다 실제 지연 비율을 모델 파일에 적고, 화면은 모델 점수 옆에 이 비율을 보여 줍니다.
- 추가: **A4의 학습한 지연 점수기, 기본은 꺼짐**([docs/PREDICT-EVAL.ko.md](docs/PREDICT-EVAL.ko.md#모델-쓰기), 로드맵 13). `ma-pmo benchmark fit-a4`가 평가한 포레스트를 평범한 JSON으로 씁니다(pickle 없음, 불러올 때 scikit-learn 불필요). `MA_PMO_A4_MODEL`로 A4가 이 파일을 씁니다. 모든 태스크에 모델이 읽는 필드가 있을 때만 쓰고, 이 모델이 점수를 매긴 경보는 모두 사람에게 갑니다. Jira 커넥터는 같은 요청에서 상태, 유형, 우선순위, 담당자, 상태 분류 변경일을 받습니다. Linear와 GitHub는 보정 표를 그대로 씁니다.
- 추가: **예측 평가**([docs/PREDICT-EVAL.ko.md](docs/PREDICT-EVAL.ko.md), 로드맵 13), `ma-pmo benchmark predict`. 트래커가 줄 수 있는 특징(`agents/risk_features.py`, 벤치마크와 A4가 같은 코드를 씁니다)으로 랜덤 포레스트를 학습합니다. 시험 이슈 41,648개에서 PR-AUC 0.961, ECE 0.043으로, A4 보정 표의 0.883보다 높고(차이 +0.079, [+0.070, +0.087]) 누수는 없습니다. 다섯째 기준은 실패합니다. 위험 통제 기준값 탐색이 첫 이슈 하나의 점수에서 멈춰, 사람 없이 확정되는 경보가 없습니다. 그래서 A4의 기본으로 쓰지 않습니다. 2차(릴리스 단위 Learn then Test, `core/risk_control.release_threshold`, 실행 전에 정함)에서도 기준값을 찾지 못했습니다. 릴리스 단위 오류율은 0.05~0.15이지만, 보정용 릴리스 332개로는 δ/20에서 Hoeffding 한계를 넘지 못합니다. 덧붙여 알게 된 것: `HITL_RISK_ALPHA` = 0.15에서 A4 표의 오류는 전체로 0.107이지만 릴리스별로는 0.162입니다.
- 추가: **공개 읽기 전용 데모**([deploy/demo](deploy/demo/README.ko.md)), README 소개 문구 아래에 링크했습니다. Hugging Face 정적 Space는 읽기 전용 데모에서 녹화한 응답(`deploy/demo/static`, 모든 페이지를 두 언어로, `snapshot.json`)으로 돌고, 같은 데모를 API와 대시보드를 담은 컨테이너 하나로도 돌릴 수 있습니다. 데모 데이터로 돌며 LLM도 키도 쓰지 않습니다. `MA_PMO_READ_ONLY=true`는 모든 호출자를 viewer로 만들고 바꾸는 요청을 모두 403으로 거부합니다([docs/AUTH.ko.md](docs/AUTH.ko.md#읽기-전용-데모)). 대시보드에는 "읽기 전용 데모" 배지가 뜹니다. 데모의 대시보드는 정적 파일(`MA_PMO_STATIC_EXPORT=1`)로 빌드해 Python이 API(`/api`)와 함께 내주므로, Next.js 서버가 노출되지 않습니다.
- 추가: **정책 갱신 평가**([docs/POLICY-EVAL.ko.md](docs/POLICY-EVAL.ko.md)), `ma-pmo benchmark policy`. 고정 검토 정책, 최근 90일에 바로 반응하는 정책, 미리 정한 점검을 통과할 때만 바꾸는 정책을 공개 Jira 벤치마크에서 비교합니다. 기준은 실행 전에 커밋했습니다. 결과: 점검 후 갱신은 보정을 조금 개선하지만 고정 정책처럼 α = 0.15에서 경보를 하나도 확정하지 못해 채택하지 않습니다. 반응하는 정책은 사람에게 가는 경보를 100%에서 41%로 줄이지만 34달 중 9달 α를 넘습니다.
- 변경: 의존성 업데이트. litellm 1.100.4, aiohttp 3.14.4, multidict 6.9.1, urllib3 2.8.0, mako 1.4.2, certifi 2026.10.18, filelock 4.3.0, langgraph-checkpoint-sqlite 3.1.2. 대시보드는 playwright-core 1.65.1, nanoid 3.3.20, source-map-js 1.3.0. 릴리스 워크플로는 최신 docker/* 액션을 씁니다(setup-qemu v4, setup-buildx v4, login v4, metadata v6, build-push v7).
- 수정: **공개 데모의 인력 히트맵**. 데모가 픽스처만 넣고 A3를 돌리지 않아 모든 칸이 0%였습니다. 이제 `deploy/demo/seed.py`가 시작할 때 A3를 돌리고, 문서 스크린샷처럼 R-03을 운영 포트폴리오에 3주 잡습니다. 정적 Space도 다시 녹화했습니다.
- 수정: **처음 실행**(사용자 피드백). uv가 있으면 `make db-init`, `make api`, `make test`, `make lint`가 `make dev`가 설치한 환경에서 돕니다(`uv run`). 모듈이 없다는 오류가 나지 않습니다. `.python-version`으로 CI와 이미지처럼 3.11을 고정했습니다. 그렇지 않으면 uv가 가장 새 Python을 골랐고, 의존성(`fastuuid`)의 휠이 없어 `make dev`가 실패했습니다. `make dev`는 다음 단계로 `make db-init`과 `make api`를 안내하고 API 키가 필요 없다고 알립니다. `.env.example`에서 자리표시 Anthropic 키를 뺐습니다. 이 키 때문에 에이전트 호출마다 Anthropic에 요청이 갔다가 거절됐습니다.
- 수정: **Docker Compose**가 공개 이미지로 오프라인 실행됩니다. `docker compose up`은 `ghcr.io/ma-pmo/ma-pmo-api`와 `-web`을 받고 모델을 정하지 않아, 없는 Ollama를 기다리지 않습니다. `LLM_MODEL`이 비어 있으면 오프라인이며 제공자를 부르지 않습니다. 소스 빌드는 `docker-compose.build.yml`로 옮겼습니다.
- Dependabot이 보안 업데이트(pip, npm)와 GitHub Actions 업데이트를 각각 PR 하나로 묶습니다.

### [0.12.0] - 2026-12-05

대시보드가 누가 일이 넘치는지 보여 주고, 역할마다 다른 첫 화면으로 열립니다. 히트맵이 사람마다 주별 부하를 다른 포트폴리오와 일정표까지 합쳐 보여 주고, 개요는 경영진, PMO, PM, 관리자 화면으로 열 수 있습니다.

- 추가: **인력 부하**(UI/UX 4단계, [docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md#인력-부하)). A3의 12주 동안 사람마다 주별 부하를 보여 주는 히트맵입니다. 이 포트폴리오의 배정, 다른 포트폴리오가 잡은 시간, 일정표 시간을 주당 가용 시간과 비교합니다. 칸을 누르면 무엇으로 찼는지 보입니다. 100%를 넘으면 A3가 계획한 뒤에 시간이 빠진 것이고, "A3 다시 돌리기"로 이 포트폴리오의 일을 옮깁니다. 아무도 맡지 못한 일은 이유와 함께 보여 줍니다. `GET /resources/load`. 데모 시드는 R-03을 두 번째 포트폴리오에도 잡아 두어, 스크린샷에 초과가 보입니다.
- 추가: **역할별 첫 화면**(UI/UX 4단계, [docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md#역할별-첫-화면)). 개요를 경영진, PMO(기본), PM, 관리자 화면으로 엽니다. 고른 것은 브라우저에 남고 `/?view=`로 링크할 수 있습니다. 이미 있는 엔드포인트만 씁니다.
- 수정: 스크린샷 스크립트가 0.10.0부터 `review-*.png`를 다시 찍지 않았습니다. 호출이 주석 뒤에 붙어 있었습니다.
- 수정: 따로 선 짧은 링크(리눅스 글꼴의 "비용")가 터치 기준 24px보다 좁았습니다. 이제 이런 링크는 너비가 24px 이상입니다.

### [0.11.0] - 2026-11-29

대시보드가 PMO가 다루는 일로 열립니다. 먼저 볼 것을 모은 개요, 마일스톤이 있는 프로젝트, 조치를 약속으로 추적하는 RAID 로그입니다. 릴리스마다 도커 이미지도 올립니다. 인과 평가와 신뢰도 평가를 돌렸지만, 효과가 미리 정한 점검을 통과하지 못해 조언과 확신도는 바꾸지 않았습니다.

- 추가: **RAID 로그**(UI/UX 3단계, [docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md#raid-로그)). 위험·가정·이슈·의존성을 한곳에 모읍니다. 에이전트가 찾은 항목(A4 위험, 막힌 태스크, 놓친 약속, 허용 범위 초과)은 볼 때마다 새로 읽고, 사람이 쓴 항목은 저장합니다. 항목에 지정한 조치는 약속(종류 `action`)이라 담당자의 받은편지함에 나오고 기한을 넘기면 보고되며, 항목은 해결 내용과 함께 닫습니다. `GET/POST /raid`, `POST /raid/{key}/actions`, `POST /raid/{key}/close`. 마이그레이션 `0022_raid_items`.
- 추가: **GHCR 도커 이미지**([deploy/README.ko.md](deploy/README.ko.md#공개-이미지)). 릴리스마다 `ghcr.io/ma-pmo/ma-pmo-api`와 `ghcr.io/ma-pmo/ma-pmo-web`을 amd64와 arm64용으로 올리고, 버전, 마이너 버전, `latest` 태그를 붙입니다. 웹 이미지는 API 주소를 컨테이너가 시작할 때 읽습니다(`MA_PMO_API_BASE`, `MA_PMO_API_KEY`). 그래서 이미지 하나를 어느 주소에서나 쓸 수 있습니다. 전에는 빌드할 때 고정되었습니다. 웹 이미지는 이제 root가 아닌 사용자로 돌고, 빠져 있던 `public/`을 담습니다(로고가 보이지 않았습니다). Compose는 `MA_PMO_API_IMAGE`, `MA_PMO_WEB_IMAGE`를 받고, Kubernetes 매니페스트는 공개 이미지를 씁니다.
- 추가: **프로젝트 화면**(UI/UX 2단계, [docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md#프로젝트)). 건전성 순 프로젝트 목록과, 프로젝트별 마일스톤(계획 날짜, 지금 속도로 본 예상 완료일, 마감일, 게이트별 최근 심사), 남은 일 기준 여유가 있는 태스크, 그리고 태스크가 늦어질 때의 계산(지연에서 여유를 빼 예상 완료일에 더하고, 마감과 비교)입니다. `GET /projects`, `GET /projects/{id}`, `GET /projects/{id}/what-if`.
- 추가: **개요 화면과 업무 중심 메뉴**(UI/UX 1단계, [docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md)). 대시보드가 PMO가 먼저 봐야 할 것으로 열립니다. 지연·허용 범위 초과 프로젝트, 높은 위험, 승인 대기, 놓친 약속, 인력 미배정이고, 항목마다 처리하는 화면으로 바로 갑니다. 프로젝트마다 기록된 사실에서 정해진 규칙으로 건전성 점수를 매기고, 항목별 값·점수·가중치·출처를 화면에 보여 줍니다(`GET /overview`). 메뉴는 업무, 분석, 관리로 묶었습니다. 전의 첫 화면은 분석의 KPI·에이전트(`/kpi`)로 옮겼고, 다른 화면의 주소는 그대로입니다.
- 추가: **리스크 인과 평가 추정**([docs/CAUSAL-EVAL.ko.md](docs/CAUSAL-EVAL.ko.md)). `ma-pmo benchmark causal`이 이슈 135,294개에 계획대로 추정합니다. 다섯 점검을 모두 통과한 효과는 없습니다. 가짜 처치가 모든 처치에서 실패해(+1.6~+4.3포인트) 보정 변수가 잡지 못한 릴리스 수준 교란을 보여 주므로, 이 추정치로 조언 기능은 만들지 않습니다.
- 추가: **리스크 인과 평가 계획**([docs/CAUSAL-EVAL.ko.md](docs/CAUSAL-EVAL.ko.md)). 추정치를 내기 전에 질문을 정합니다. 막힌 태스크를 풀거나, 시작하거나, 담당자를 정하면 지연 가능성이 얼마나 줄어드는가입니다. 방법(교차 적합 AIPW, 릴리스 단위 구간)과, 효과를 사람에게 보여 주기 전에 통과해야 할 점검 다섯 가지(겹침, 균형, 가짜 처치, 조직 하나씩 빼기 안정성, 정밀도)도 정합니다.
- 추가: **동적 신뢰도 평가**([docs/TRUST-EVAL.ko.md](docs/TRUST-EVAL.ko.md)). `ma-pmo benchmark trust`가 A4의 고정 확신도 표와, 조직마다 알려지는 결과로 배우는 표를 누수 없이 비교합니다. 기준은 실행 전에 정했습니다. Brier와 전체 ECE는 좋아졌지만 조직별 ECE는 나아지지 않아(0.1231에서 0.1268로) 고정 표를 그대로 둡니다.
- 변경: **결정이 근거를 인용**([docs/RECORDS-EVAL.ko.md](docs/RECORDS-EVAL.ko.md)). 게이트 심사(A6), 보고서(A5), 위험 경보(A4), 인력 배정(A3)이 기대는 트래커 필드, 메시지, 교훈을 인용합니다. 근거까지 추적이 시나리오에서 64%에서 100%로, 리뷰 사례에서 76%에서 100%로 올랐습니다. 인용한 근거가 실제로 있는지 새로 재며, 4,239개 모두 있습니다. 목표는 바꾸기 전에 커밋했습니다.

### [0.10.1] - 2026-11-28

개인정보 가림을 기본으로 적용하고, 숨은 지시문 검사를 본 적 없는 공개 데이터로 쟀습니다. 거기서는 공격 대부분을 놓쳐서, 방어가 아니라 기록에 남는 신호로 둡니다.

- 변경: **입력 가드레일 2차**([docs/GUARDRAILS-EVAL.ko.md](docs/GUARDRAILS-EVAL.ko.md)). 검사를 바꾸기 전에 새 사례를 커밋했습니다. `pii_mask`는 앞자리 0이 없는 국제 형식 전화번호와 띄어쓰기·구분자 없는 주민등록번호(생년월일 확인)도 찾고, 새 사례에서 기준을 충족해 기본으로 적용합니다. `injection_check`는 모델에게 하는 말과 작업을 뒤집는 지시도 찾고 JSON 문자열을 하나씩 읽습니다. 새 사례는 통과했지만 1차 대조 사례에서 평범한 글을 더 막았고, 1차의 바꿔 말한 지시 세 개는 여전히 통과해서 관찰 모드로 남습니다. `ma-pmo eval --guardrails --round 1|2`.
- 추가: **숨은 지시문 3차**. `ma-pmo eval --guardrails --round 3 [--classifier MODEL]`이 `injection_check`를 본 적 없는 공개 데이터 두 개로 잽니다. deepset/prompt-injections(Apache-2.0)와 kimchunsik03/KoreanGuardrail(CC BY 4.0)이고, 고정 리비전으로 내려받으며 커밋하지 않습니다. 패턴은 공격의 97.7%(영어·독일어), 93.0%(한국어)를 통과시켰고 평범한 글은 막지 않았습니다. protectai의 영어 분류기는 영어에서 58.6%를 통과시켰고, 한국어 평범한 문장은 68.1%를 막았습니다. `injection_check`는 관찰 모드로 남습니다.

### [0.10.0] - 2026-11-28

감사할 수 있는 거버넌스(로드맵 8, 9, 10). 모든 결정이 이유, 근거, 사람, 알림과 함께 기록으로 남습니다. 결정이 만든 의무는 추적되고, 놓치면 보고 단계를 밟으며, 에이전트는 추측하지 않고 묻습니다. 가드레일, 허용 범위, 직무 분리는 버전이 붙는 정책으로 정하고, 정지 스위치와 증거 묶음이 있습니다. 각 부분을 첫 실행 전에 정한 기준으로 평가했습니다. 기준을 충족한 가드레일 세 가지는 기본으로 적용하고, 숨은 지시문 검사와 개인정보 가림은 관찰 모드로 남습니다.

- 추가: **대화 봉투**(로드맵 8, 1단계). 메시지에 `conversation_id`(실행, 실행 밖이면 새 id), `in_reply_to`, `reply_by`(FIPA ACL)가 붙고, 검토 판정은 판정 대상 결정에 답합니다. `GET /messages?conversation=`과 `GET /messages/{id}/thread`(답 관계가 있는 대화). 마이그레이션 `0014_message_envelope`.
- 추가: **결정 기록**(로드맵 8, 2단계). 커밋 게이트 결정, 승인, 워크플로 게시, 예산, 재생 추천이 모두 MADR 형식 기록(근거, 대안, 결과, 결정자, 자문)을 남기고, 같은 대상의 새 결정은 이전 결정을 대체합니다. `GET /decisions`, `GET /decisions/{id}`. 승인에 `rationale`이 붙고, 거절하거나 이의가 제기된 결정을 승인할 때는 필수입니다(없으면 400). 승인 화면이 사유를 묻습니다. 마이그레이션 `0015_decision_records`.
- 추가: **소통 기록**(로드맵 8, 3단계). 알림 시도마다 보냄·실패·건너뜀과 그 이유(dry run, 알림 채널 없음, 구독 안 함, 일시 중지)가 메시지·결정·승인·실행과 함께 기록됩니다. `GET /communications`. 결정 기록을 id로 조회하면 `informed`에 나옵니다. 백그라운드 발송이 호출한 워크스페이스를 유지합니다. 마이그레이션 `0016_communications`.
- 추가: **출처(provenance) 내보내기**(로드맵 8, 4단계). `GET /decisions/{id}/provenance`가 결정을 W3C PROV-JSON으로 돌려줍니다(엔터티: 결정·메시지·검토·근거, 활동: 실행 단계·커밋 게이트·승인, 에이전트: A1-A8과 사람). 표준 PROV 도구로 읽을 수 있습니다.
- 추가: **결정 기록 화면**(로드맵 8, 5단계). 결정 기록 페이지(종류·상태·프로젝트로 거르기, 기록 하나를 MADR 순서로 보기, PROV-JSON 내려받기), 브라우저 입력창 대신 승인 항목마다 붙은 사유 입력란, 워크플로 화면의 실행별 메시지와 알림(결정과 그에 답한 검토, 모든 알림 시도). 승인 알림이 실행과 연결됩니다.
- 추가: **기록 완전성 평가**(로드맵 8, 6단계). `ma-pmo eval --records`가 기본 시나리오 20개와 검토 사례 35개를 대리 사용자·대리 알림 채널로 돌려 결정 기록, 사유 보존과 강제, 실행 단계까지의 출처, 알림 시도 기록을 측정합니다. 모두 100%입니다. 근거 인용(64%, 76%)은 남은 과제로 보고합니다. docs/RECORDS-EVAL.ko.md 참고.
- 추가: **약속**(로드맵 9, 1단계). 조건부 게이트의 조건, 승인 때 붙인 조건, 채택한 검토 대안이 약속(채무자, 채권자, 할 일, 기한)이 되고, Singh의 상태와 조작(detach, discharge, cancel, release, delegate, assign)을 따릅니다. 조작마다 결정의 대화에 `commitment.v1` 메시지가 남습니다. 트래커가 게이트 기준 통과를 확인하면 조건을 이행 처리합니다. `GET /commitments`, `POST /commitments/{id}/{op}`, `POST /commitments/check`. 승인에 `conditions`, `adopt`가 붙습니다. 마이그레이션 `0017_commitments`.
- 추가: **기한과 보고 단계**(로드맵 9, 2단계). 실행 전, 트래커 웹훅, `POST /commitments/sweep`, `ma-pmo commitments sweep`(cron)으로 점검이 돌아 기한이 지난 약속을 위반으로 바꾸고, `MA_PMO_COMMITMENT_ESCALATE_DAYS`마다 채무자 알림 → 책임자 알림 → 결정 재검토(승인 큐로 복귀) 순으로 올립니다. 단계마다 메시지와 알림(`commitment.violated`, `commitment.escalated`, `decision.reopened`)이 남고, 반복해도 같은 단계를 두 번 하지 않으며 밀린 단계를 따라잡습니다. A4가 미이행 약속을 리스크 신호로 봅니다. 마이그레이션 `0018_commitment_escalation`.
- 추가: **질문**(로드맵 9, 3단계). 검토된 목록에 있는 사실이 없으면 에이전트가 추측하지 않고 사람에게 묻습니다(`question.v1`, 질문받은 사람의 약속). 질문한 단계와 그 단계가 필요한 단계만 기다리고(실행 `input_required`), 답(`POST /questions/{id}/answer`, 형식 확인)이 오면 실행이 이어집니다. `MA_PMO_QUESTION_DUE_DAYS`까지 답이 없으면 보수적 기본값으로 진행하고 결과를 확인 안 됨으로 표시합니다. 첫 사실: A2가 프로젝트 시작일을 묻습니다. 답을 기다리던 실행은 승인 대기에서 멈추도록 설정하지 않았다면 대기 중인 승인이 있어도 이어집니다.
- 추가: **역할(RACI)**(로드맵 9, 4단계). 결정 종류와 프로젝트마다 실행(R)·책임(A)·자문(C)·통보(I)를 지정합니다(`/roles`, 변경은 관리자, 가장 구체적인 지정이 우선). 책임자가 지정되면 그 사람만 승인할 수 있고(아니면 403), 알림에 받는 사람(decide, consult, inform)이 담기며, 결정 기록에 사람 이름이 남습니다. 약속은 R이 A에게 지고, 질문은 R에게, 보고 단계는 A에게 갑니다. 지정이 없으면 바뀌는 것이 없습니다. 마이그레이션 `0019_role_assignments`.
- 추가: **받은편지함, 역할 지도, 보고 단계 타임라인**(로드맵 9, 5단계). 에이전트 질문과 열린 약속을 다루는 받은편지함(형식에 맞춰 답하기, 근거와 함께 완료, 넘기기, 놓아주기), 역할 화면(RACI 지도, 지정과 삭제), 결정 기록별 약속과 이력, 승인 큐의 결정권자와 재검토 표시, 워크플로 실행의 "답 대기". `GET /commitments?decision=`.
- 추가: **약속 평가**(로드맵 9, 6단계). `ma-pmo eval --commitments`가 조건부 게이트와 질문을 제때·늦게·응답 없음으로 움직이는 이해관계자 시뮬레이션에 돌리고, 첫 실행 전에 정한 기준 여섯 가지(놓쳤는데 모름, 지켰는데 미이행 처리, 보고 안 됨, 재검토 안 됨, 불필요한 질문, 표시 없는 기본값)를 잽니다. 모두 0입니다. docs/COMMITMENTS-EVAL.ko.md 참고.
- 추가: **가드레일 엔진과 정책**(로드맵 10, 1단계, [docs/GUARDRAILS.ko.md](docs/GUARDRAILS.ko.md)). 통제 지점의 점검이 허용·수정·물음·차단으로 답하고, 모드(`off`, `observe`, `enforce`)는 버전이 붙는 워크스페이스 정책이 정합니다. 결과는 모두 `guardrail.v1` 기록으로 남습니다(`GET /guardrails`). LLM 예산과 결과 스키마 점검이 `budget`, `schema` 가드레일이 되었고 예전처럼 적용됩니다. `GET/PUT /policy`, `GET /policy/versions`(변경은 관리자, 변경마다 결정 기록). 실행마다 정책 버전이 남습니다. 마이그레이션 `0020_policy_guardrails`.
- 추가: **허용 범위와 예외**(로드맵 10, 2단계). 워크스페이스·포트폴리오·프로젝트마다 일정(지연 일수), 품질(SPI), 리스크(심각도), 범위(미배정 비율)의 한도를 둡니다. 비용과 편익은 트래커에 데이터가 없어 선언만 하고 측정하지 않습니다. 하위 단계는 좁히기만 할 수 있습니다. `tolerance` 가드레일(기본 observe)은 결과가 한도를 넘을 것으로 예상되면 예외를 띄워 예측값·한도와 함께 승인 큐로 보냅니다. `GET/PUT /tolerances`.
- 추가: **입력·실행 가드레일과 정지 스위치**(로드맵 10, 3단계). `injection_check`(LLM 프롬프트·목표·웹훅에 숨은 지시문, 영어·한국어. 켜면 호출을 막아 에이전트가 규칙 기반으로 대체하고 목표·웹훅은 400), `pii_mask`(LLM 호출 전 이메일·전화·주민등록·카드번호 가리기, 값은 기록하지 않고 개수만), `execution_allowlist`(허용된 알림 채널과 호스트, 나가는 것 기록). 모두 기본 observe. `PUT /stop`은 읽기와 시험 실행은 두고 알림·확정(`all`), 에이전트, 알림 채널을 멈춥니다.
- 추가: **직무 분리**(로드맵 10, 4단계). `segregation` 가드레일(기본 observe)은 에이전트·시스템 행위자와 실행을 요청한 사람(실행에 `requested_by`가 남습니다)의 결정을 거부하고, 기준(결정 종류, 리스크 심각도, 허용 범위 예외) 이상이면 서로 다른 두 사람의 승인을 요구합니다. 첫 승인은 서명으로 남고 승인 화면에 보입니다. 마이그레이션 `0021_approval_signoffs`.
- 추가: **정책 화면과 증거 묶음**(로드맵 10, 5단계). 정책 화면(정지 스위치, 가드레일 모드, 워크스페이스 허용 범위, 버전 기록, 증거 내려받기), 가드레일 기록 화면(가드레일별, 찾은 것만 거르기), 상단 바의 관리자용 정지 스위치와 "정지됨" 배지. `GET /evidence`와 `ma-pmo evidence`가 기간 동안의 정책, 가드레일 결과, 예외, 승인을 묶고 NIST AI RMF, ISO/IEC 42001 부속서 A, EU AI Act 9·12·14조와 연결합니다(출발점일 뿐 적합성을 주장하지 않습니다).
- 추가: **가드레일 평가**(로드맵 10, 6단계). `ma-pmo eval --guardrails`가 각 가드레일을 적용 모드로 놓고 공격과 대조 사례를 돌립니다. 기준은 첫 실행 전에 정했습니다. 예외 없는 초과 0, 통과한 공격 0, 잘못 막음 5% 이하, 실행 시간 p95 증가 10% 이하입니다. `tolerance`, `execution_allowlist`, `segregation`은 기준을 충족해 이제 기본으로 적용합니다. `injection_check`(바꿔 말한 지시가 통과)와 `pii_mask`(국제 형식 휴대전화 번호를 가리지 못함)는 관찰 모드로 남습니다. docs/GUARDRAILS-EVAL.ko.md 참고.

### [0.9.0] - 2026-11-21

실제 릴리스 이력으로 잰 에이전트(로드맵 3)와 의미 있는 확신도(로드맵 11). 공개 Jira 릴리스 2,367개의 재생과 기준선·지표, 그 결과로 보정한 A4 확신도, 보장이 있는 검토 기준, 에이전트와 보고서가 함께 쓰는 SPI, 그리고 Word 보고서와 알림 링크, MCP 도구.

- 추가: **빠른 모델이 크게 벗어나면 A4가 표준 모델에 다시 묻습니다**(로드맵 11, 3단계). `model_tier: fast` 단계에서 규칙 기준선과 두 단계 이상 벌어진 평가는 표준 모델에 다시 묻고 그 답을 씁니다. KPI 이벤트에 `deferred`가 남습니다(`MA_PMO_A4_DEFER=false`로 끔).
- 수정: **에이전트와 보고서가 같은 SPI를 씁니다**(`agents/evm.py`). A2의 KPI와 A6 게이트의 "SPI ≥ 0.8"은 공수 완료율을 써서, 계획의 절반 시점에 절반 끝난 프로젝트가 0.5로 G3에 떨어졌습니다. 이제 보고서처럼 기준일의 획득 가치 ÷ 계획 가치를 쓰며, 계획 종료 후에는 달라지지 않습니다. A2의 `schedule.v1`에 CPM 완료일(태스크마다 한 사람, 하루 8시간) 옆에 획득 가치 `forecast_finish`가 더해지고 지연 KPI가 이를 씁니다. 데모 기준일(2026-02-16)에서 PROJ-14·PROJ-31의 G3가 불통과에서 조건부가 되고, 검토가 PROJ-31 게이트에 이의를 답니다(A4는 고위험으로 봄). 골든 트레이스도 그에 맞게 바뀝니다.
- 추가: **보장이 있는 검토 기준**(로드맵 11, 2단계). `HITL_RISK_ALPHA`(와 `HITL_RISK_DELTA`, 기본 0.1)를 정하면 A4 경보는 보정표의 시험 릴리스로 고른 기준값 아래에서 사람에게 갑니다. 사람 없이 확정되는 경보의 틀린 비율이 확률 1 − δ로 α 이하가 되게 고릅니다(고정 순서 검정과 Clopper–Pearson 상한, `core/risk_control.py`). 벤치마크에서 α = 0.15이면 0.74입니다. 기본은 꺼져 있고, 다른 에이전트는 `HITL_CONFIDENCE_THRESHOLD`를 씁니다.
- 추가: **A4 확신도 보정**(로드맵 11, 1단계. [docs/BENCHMARK.ko.md](docs/BENCHMARK.ko.md)). 모든 경보에 0.85 대신, 경보가 가리키는 태스크가 밀릴 확률을 보고합니다. 공개 Jira 벤치마크에서 같은 근거(막힘·정체·진행)를 가진 이슈에 일어난 일을 표로 씁니다(`fixtures/a4_calibration.json`, `agents/risk_calibration.py`. 직접 만든 표는 `MA_PMO_A4_CALIBRATION`). `ma-pmo benchmark calibrate DIR`가 표를 만듭니다. 최근 릴리스에서 ECE가 0.223에서 0.070으로 줄었습니다. 데모에서 A4 경보는 0.74와 0.78이며, 골든 트레이스는 그 값만 바뀝니다.
- 추가: **보고서: Word, 알림 링크, MCP, 충실도**(로드맵 12). `docx` 내보내기(`ma-pmo report export --format docx`, `GET /reports/{id}/export?format=docx`, 보고서 화면의 Word 버튼)와 새 extra `ma-pmo[export]`. `report.generated` 알림 제목에 보고서 종류가 붙고 보고서 화면의 그 보고서로 연결됩니다. MCP 도구 `latest_report`. `ma-pmo eval`과 `GET /eval`이 저장된 서술이 어떻게 쓰이고 검사됐는지 셉니다(`faithful_rate`, 교체 수, 예시).
- 추가: **벤치마크 재생**(로드맵 3, 2단계. [docs/BENCHMARK.ko.md](docs/BENCHMARK.ko.md)). `ma-pmo benchmark prepare <덤프> --out DIR`가 쓸 수 있는 릴리스와 이슈 전체 이력을 남기고, `ReplayTracker`가 T 시점에 트래커가 보여 주던 릴리스를 보통 트래커 계약으로 내줘서 실제 에이전트가 그 위에서 돕니다(`ma-pmo benchmark replay DIR <컬렉션>/<버전>`). 이슈 이력이 해결, 우선순위, 담당자, 원래 추정치, 막는 링크의 변경도 남깁니다. 테스트가 T 이후에 모든 필드를 무작위로 바꿔도 트래커가 똑같이 보이는지 확인합니다. `build_project`가 기준일을 받습니다.
- 추가: **벤치마크 채점**(로드맵 3, 3단계). `ma-pmo benchmark run DIR`가 T에 예정된 이슈마다 채점기 네 개(모두 밀림, 진척, 태스크별 A4 규칙 신호, `benchmark/features.py`의 이슈 지연 연구 특징으로 만든 랜덤 포레스트)로 점수를 매기고, 앞의 70% 릴리스로 학습해 PR-AUC(부트스트랩 구간), ROC-AUC, F1, Brier, ECE, 컬렉션별 결과를 냅니다. 전체 덤프에서 포레스트는 PR-AUC 0.964, A4 신호는 0.881이며, A4 신호는 시작된 이슈에서 우연 수준이고 보정이 크게 어긋나 있습니다(ECE 0.22). `benchmark` extra에 `scikit-learn`이 들어갑니다.
- 수정: 벤치마크에서 "T에 미해결"과 "출시까지 해결"을 해결 필드의 변경 이력으로 판단합니다. 최종 해결일로 판단하면 T 전에 해결됐다가 나중에 다시 열린 이슈가 T에 열린 것으로 세어졌습니다. 출시 14일 전 기준 쓸 수 있는 릴리스는 이제 2,367개입니다(이전 2,466개).

### [0.8.0] - 2026-11-20

PMO가 보낼 수 있는 보고서(로드맵 12): 받는 사람별 다섯 종류, LLM이 아니라 계획에서 계산한 수치, 직전 보고 이후 변화, LLM 서술이 수치와 맞는지 검사, 내려받기가 있는 보고서 화면. 공개 Jira 이력 벤치마크(로드맵 3)의 첫 단계도 들어 있습니다.

- 추가: **대시보드 보고서 화면**(로드맵 12). 최신순 목록과 종류 필터, 내려받을 때와 같은 모습의 보고서, 직전 보고 이후 변화, HTML·Markdown·CSV·JSON 내려받기, 인쇄·PDF 저장, 보고 워크플로를 실행해 새 보고서를 쓰는 버튼. 내려받기에도 워크스페이스와 API 키 헤더가 붙습니다.
- 추가: **보고서가 바뀐 것을 말하고, LLM 서술을 검사합니다**(로드맵 12, 2단계. [docs/REPORTS.ko.md](docs/REPORTS.ko.md)). 규칙이 같은 범위·종류의 이전 보고서와 비교합니다(`reports/insights.py`): 허용 범위 이탈·복귀, 상태 악화·개선, 예상 완료일 지연, 진척 없음, 새 high 리스크, SPI 3회 연속 하락. 각각 근거 사실을 인용하고 조치를 제안하며 중요도 순으로 보고서 앞에 옵니다("직전 보고 이후"). LLM 서술의 모든 숫자·날짜·id를 사실과 대조하고(`reports/grounding.py`), 하나라도 맞지 않으면 규칙 서술로 바꾸고 추적에 대체 경로를 표시하며 report.v2의 `grounding`에 기록합니다.

- 추가: **PMO가 쓸 수 있는 보고서**(로드맵 12, 1단계. [docs/REPORTS.ko.md](docs/REPORTS.ko.md)). 다섯 종류(`status` PRINCE2 하이라이트, `executive` 한 장, `exception`, `gate` 의사결정 자료, `closure`)를 워크플로의 A5 단계에서 고르고(`"params": {"kind": ...}`), 기본 워크플로는 각각 하나씩 정해 두었습니다. `audience`, `projects`(프로젝트 보고서), `as_of`도 정할 수 있습니다. 수치는 LLM 없이 계산합니다(`reports/facts.py`): 진척, 트래커 계획 날짜 기준의 시간 SPI, 획득 가치 기반 예상 완료일과 여유, red·amber·지연 수, 허용 범위 검사(`MA_PMO_TOLERANCE_SPI`, `MA_PMO_TOLERANCE_SLIP_DAYS`)를 같은 범위·종류의 직전 보고서 값과 함께 내고, A4 리스크, A6 게이트 결정, A7 교훈, 승인 대기 항목을 붙입니다. 새 `report.v2`로 저장하고 다른 에이전트에게는 여전히 `report.v1`을 게시하므로 확정 게이트와 검토는 그대로이며, 골든 트레이스는 A5 요약 한 줄만 바뀝니다. `GET /reports`, `/reports/latest`, `/reports/{id}`, `/reports/{id}/export?format=md|html|csv|json`과 `ma-pmo report list | show | export`로 보고 내려받습니다.
- 추가: **공개 Jira 이력의 벤치마크 커버리지**(로드맵 3, 1단계). `ma-pmo benchmark coverage <덤프>`가 Public Jira Dataset의 mongodump를 MongoDB 없이 스트림으로 읽고(`benchmark/dump.py`), 이슈마다 fix version과 상태를 시점 T로 되돌리고 출시 다음 날의 결과(제때, 빠짐, 미해결, 늦은 종료는 제외)를 읽은 뒤(`benchmark/history.py`), 쓸 수 있는 릴리스를 세어 진행 기준과 비교합니다(`benchmark/coverage.py`). 새 extra `ma-pmo[benchmark]`(pymongo의 bson). 규칙과 스파이크 결과는 [docs/BENCHMARK.ko.md](docs/BENCHMARK.ko.md).

### [0.7.1] - 2026-11-15

책 『하네스 엔지니어링』을 0.7.0으로 쓰며 찾은 문제를 고쳤습니다. 주석으로만 적힌 계약, 기록되지 않던 대체 경로와 출처, 결정과 일치하는데도 이의를 단 검토, 구성 요소 자신의 출력을 세던 측정입니다.

- 변경: **A2와 A6가 A7의 교훈을 인용합니다**(`agents/lessons.py`). 워크플로가 A7을 읽게 허락한 곳(knowledge_kickoff, new_project_intake, estimation_review, estimation_calibration에서 A2가 `upstream`을 읽고, A6는 검토로 읽음)에서 일정·게이트 메시지의 근거에 A7의 답과 인용된 교훈이 들어가고, A6 체크리스트에 `lessons_reviewed`가 생깁니다. 교훈은 CPM 일정과 게이트 결정 옆에 기록될 뿐 그것을 바꾸지 않습니다.
- 변경: **H4는 다른 에이전트가 기댄 것을 셉니다.** 검색이 찾은 교훈 수가 아니라, 실행들에서 A7의 답을 인용한 다른 에이전트의 메시지 수입니다(`coverage_gain`, `citing_agents`, `runs_with_a7`). A7이 포함된 실행이 없으면 데이터 부족입니다. 제거 실험 보고서에 `cited_by_others`가 생기고, 실습 3의 마지막 항목은 다른 에이전트가 A7을 인용하는지 봅니다(A7을 빼면 A7 자신의 발견은 언제나 사라지므로, 발견 수 감소는 실행되었다는 뜻일 뿐이었습니다).
- 변경: **게이트 교차 검사가 결정을 봅니다.** 미통과 게이트에서는 깨진 제약이 결정과 일치하므로 이의 대신 같은 근거로 `VERIFIED`를 남깁니다. 데모 데이터에서 검토 보류가 5건에서 1건이 되었고(빠진 4건은 PROJ-31의 미통과 G3 게이트), 라벨 사례 평가는 그대로입니다. go_nogo_decision, resource_conflict, risk_escalation, risk_rebalance의 골든 트레이스가 이에 따라 바뀝니다.
- 변경: **알림을 백그라운드에서 보냅니다**(`dispatch.emit_later`). 느리거나 응답 없는 웹훅이 실행을 붙잡지 않습니다(10초 멈춘 웹훅이 이벤트 3개짜리 실행에 15초를 더했습니다). 연속 3번 실패한 알림은 60초 동안 건너뜁니다(`integration_paused`). `emit`은 테스트와 연동 테스트 엔드포인트를 위해 그대로 즉시 보냅니다.
- 수정: `risk_alert.v1.severity`, `gate_review.v1.decision`, `report.v1`의 프로젝트 `status`를 `Literal` 타입으로. 허용 값이 주석에만 있어 `"High"`, `"높음"`이 검증을 통과하고 승인 게이트·알림·검토를 건너뛰었습니다. LLM에 주는 JSON 스키마에도 값이 들어가며, 틀린 답은 규칙 경로로 넘어갑니다.
- 수정: A4 대체 경로를 로그(`risk_fallback`)와 트레이스(`mark_fallback("A4 risk")`)에 남깁니다. 트레이스에 보이지 않던 유일한 대체 경로였습니다.
- 수정: A4의 선행 기간 KPI에 어느 경로가 판정했는지(`meta.path`: `llm`·`rule`) 남깁니다. 규칙 경로에서는 `severity_llm`과 `agreement`가 규칙 값 대신 비어 있습니다.
- 수정: A7이 검색하지 않은 교훈의 인용을 버리고, 인용 발췌는 교훈 원문을 쓰며, 검색하지 않은 교훈을 답에 적으면 추출형 답으로 바꿉니다. 이전에는 LLM이 지어낸 출처(예: `LL-999`)가 인용으로 게시되었습니다.
- 수정: H5 설명을 층별 결과에서 만듭니다. 결과와 관계없이 늘 "복잡성이 높으면 SPI가 낮다"고 말했습니다.
- 수정: 조직 데이터에 양식의 예시 행이나 측정 기준선(보고 시간, 견적 오차)이 그대로 남아 있으면 `ma-pmo template validate`가 경고하고 보고서에 표시합니다. 이전에는 조용히 통과해 조직의 결과로 보고되었습니다.
- 수정: `ma-pmo budget show`가 1달러 미만 금액을 센트로 반올림하지 않습니다($0.005가 $0.01로 보였습니다).
- 수정: `hitl`과 체크포인터 설명이 LangGraph interrupt를 말하던 문제. 실행은 단계를 건너뛰고 `run_step` 행을 남겨 멈춥니다.

### [0.7.0] - 2026-11-09

로드맵 7: 에이전트의 결정을 확정 전에 서로 대조합니다. ArcticSwarm을 따랐습니다([docs/REVIEW.ko.md](docs/REVIEW.ko.md), [평가](docs/REVIEW-EVAL.ko.md)).

- 변경: README 스크린샷과 데모 GIF를 다시 찍었습니다. 승인 큐에서 검토 대기로 보류된 결정과 실행 게시판 화면을 새로 넣었습니다.
- 추가: 단계가 읽을 수 있는 범위(로드맵 7, [#71](https://github.com/ma-pmo/ma-pmo-ext/issues/71)). 워크플로 단계의 `reads`는 `isolated`(기본, 지금과 같은 동작으로 상태에 `board`가 없음), `upstream`(기다리는 모든 단계의 게시물), `board`(앞선 모든 열의 게시물) 중 하나이며, 실행기가 강제합니다. 에이전트는 `ma_pmo.sdk.board_posts`로 읽습니다. 메시지에 `evidence`(메시지, 트래커 필드, 교훈에 대한 참조, 마이그레이션 `0012_message_evidence`)가 생기고 `publish(..., evidence=...)`로 남깁니다. `GET /runs/{id}/board`는 한 실행의 게시물과 각 단계가 읽을 수 있던 범위를 보여 줍니다. 기본 워크플로는 격리된 그대로입니다. ArcticSwarm(Yoon et al., 2026, arXiv:2609.01870)의 게이트 게시판을 참고해 독립적으로 구현했습니다.
- 추가: builder 검토([docs/REVIEW.ko.md](docs/REVIEW.ko.md)). 워크플로가 읽기를 허락하면 A6가 프로젝트마다 `gate.no_open_high_risk`(A4), `gate.staffed`, `gate.allocation_by_deadline`(A3)에 대한 `review.v1` 판정(`VERIFIED` 또는 `CHALLENGE`, 근거 포함)을 게시하고, A5는 A4가 제기한 리스크를 핵심 리스크에 넣은 뒤 `report.covers_risks`를 게시합니다. 근거 단계를 읽을 수 없는 제약은 확인하지 않습니다. `allocation.v1`에 `unstaffed`(과부하 경보의 데이터 형태)가 생기고, 근거가 아무것도 게시하지 않은 `step`을 가리킬 수 있습니다. 0.6.0 스파이크의 충돌은 모두 CHALLENGE, 대조군은 VERIFIED로 판정됩니다.
- 추가: A8 감사와 검토 워크플로([docs/REVIEW.ko.md](docs/REVIEW.ko.md#전담-검토-a8-감사)). 워크플로에 `"review": true`를 주면 실행마다 A5·A6 단계가 `upstream`을 읽고, 마지막에 게시판 전체를 읽는 A8 단계가 추가되어 모든 게이트 결정과 보고서에 `dedicated` 판정을 남깁니다. builder와 같은 규칙을 쓰지만 builder의 판정은 읽지 않습니다. A1은 A8에 위임하지 않습니다(`AgentSpec.routable=False`, 플러그인도 사용 가능). `GET /workflows`에 `review`가 나옵니다.
- 추가: 확정 게이트([docs/REVIEW.ko.md](docs/REVIEW.ko.md#확정-게이트), 마이그레이션 `0013_approval_reason`). 검토를 켠 실행이 끝나면 게이트 심사와 보고서는 어떤 검토자도 이의를 제기하지 않고 A8이 해당 제약을 모두 확인한 경우에만 확정되고, 나머지는 `review_pending`으로 승인 큐에 들어갑니다. `GET /approvals`가 이의 내용과 이유·근거, 아무도 확인하지 못한 항목을 보여 줍니다. 이미 승인 대기인 결정은 승인 하나를 유지합니다. 결과는 실행과 함께 저장됩니다(`commit`). 0.6.0 스파이크의 게이트 충돌 9건이 이제 모두 사람에게 전달되고, 대조군은 아무에게도 묻지 않습니다.
- 추가: 대안([docs/REVIEW.ko.md](docs/REVIEW.ko.md#대안)). A8이 이의를 제기한 게이트 결정마다 사람이 대신 택할 수 있는 결정을 LLM 없이 게시판에서 계산해 게시합니다. A4 완화 조치를 조건으로 통과, 부족한 스킬 주당 시간 추가, 마감을 A3 계획이 끝나는 주로 조정 등입니다. 이의가 있는 결정은 대안이 하나 이상 필요하며(없으면 `alternative`가 빠진 것으로 표시), 승인 항목에 이의와 함께 보입니다.
- 수정: 확정 게이트가 이의가 제기된 제약까지 `missing`(아무도 확인하지 못함)에 넣던 문제. 이제 확인되지 않은 것만 넣습니다.
- 수정: `ma_pmo.__version__`이 0.4.0 이후 갱신되지 않아 `ma-pmo --version`, API·MCP 서버 정보, 트레이스의 `service.version`, 평가 보고서가 틀린 버전을 보고하던 문제. 이제 설치된 패키지에서 읽습니다.
- 추가: 대시보드의 검토 화면([docs/REVIEW.ko.md](docs/REVIEW.ko.md#대시보드에서)). 보류된 승인에 **검토 대기**와 함께 이의, 인용한 게시물, 대안, 확인되지 않은 항목이 나옵니다. 워크플로 화면에 **읽기** 열과, 끝난 실행의 **게시판** 카드(단계별 읽기 범위, 게시물과 판정, 확정·보류된 결정)가 생기고, 편집기에서 단계별 **읽기**와 **모든 실행 검토**를 정합니다. `GET /runs/{id}/board`에 `review`와 `commit`이 추가되고, 승인 항목의 근거에 인용한 게시물의 에이전트와 스키마가 나옵니다.
- 추가: 검토 평가([docs/REVIEW-EVAL.ko.md](docs/REVIEW-EVAL.ko.md), `ma-pmo eval --review`). 라벨이 붙은 사례 35개(충돌 23, 대조군 12)를 ArcticSwarm 표 3처럼 누적 조건에서 실행하고, 데모 시나리오 20개의 업무량을 잽니다. 확정 게이트가 있으면 게이트 충돌이 모두 양쪽 근거와 함께 사람에게 전달되고, 대조군은 보류되지 않으며, LLM 호출은 늘지 않습니다. 데모 데이터에서 검토는 새로 승인을 요청하지 않습니다. ArcticSwarm(arXiv:2609.01870, CC BY 4.0) 출처를 NOTICE, README, CITATION.cff `references`, docs/REVIEW.ko.md에 표기했습니다.
- 변경: **모든 실행을 기본으로 검토합니다**(미리 정한 기준 충족, 평가 참고). `WorkflowSpec.review` 기본값이 true가 되어 A5·A6가 앞 단계를 읽고, 마지막에 A8 단계가 돌며, 확정 게이트가 확정 여부를 정합니다. `"review": false`로 끌 수 있습니다. 골든 트레이스에는 A8 단계와 검토 메시지가 추가되며, 그 밖에는 바뀌지 않습니다.
- 변경: 대안은 기본으로 끕니다(`MA_PMO_REVIEW_ALTERNATIVES=true`로 켬). 평가에서 확정 결과를 바꾸지 않는 것으로 나왔습니다.
- 수정: 검토로 확장된 실행의 그래프가 항상 이전 버전으로 표시되던 문제. 이제 현재 워크플로의 검토 형태와 비교합니다.
- 수정: 승인 큐와 시나리오 화면의 감사 로그 시각이 UTC 시계 시각이던 문제. 이제 UI 언어 형식의 현지 시각입니다.
- 수정: 이미 메시지를 게시한 단계를 재시도하면 `publish`가 저장되지 않은 새 `message_id`를 돌려주던 문제. 이제 저장된 id를 돌려줍니다.

### [0.6.0] - 2026-11-08

- 변경: README 스크린샷과 데모 GIF에 새 워크플로·비용 화면을 넣었습니다. 화면에 보이는 예시 비용, 예산, 추천은 `docs/capture_seed.py`로 만들며, 어떤 제공자도 호출하지 않습니다.
- 수정: 대시보드가 실행·버전·승인 시각을 UTC가 아니라 현지 시각인 것처럼 보여 주던 문제(Asia/Seoul에서 9시간 이르게 표시). 날짜 형식도 UI 언어가 아니라 브라우저 설정을 따랐습니다. 이제 UTC로 읽어 현지 시각으로, UI 언어 형식에 맞춰 보여 줍니다.
- 수정: 휴대폰에서 상단 바가 비좁던 문제. 공간이 모자라면 화면 이름을 줄이고, API 상태는 점만 보여 줍니다(글자는 화면 낭독기와 툴팁으로 남습니다).
- 수정: 시험 실행이 임시 워크스페이스의 LLM 비용을 버리고 예산도 무시하던 문제. 이제 그 비용이 워크스페이스 원장에 남고(`purpose: dry_run`), 워크스페이스 예산이 적용됩니다.
- 수정: 한 포트폴리오를 배분하면 모든 포트폴리오의 계획이 지워지던 문제. 이제 A3는 자기 계획만 교체하고, 없는 범위는 아무것도 지우지 않습니다.
- 수정: 두 포트폴리오가 공유하는 사람이 이중 배정될 수 있던 문제. 다른 포트폴리오에 잡힌 시간은 이제 바쁜 시간으로 계산합니다.
- 수정: 배분이 항상 2026-W03에서 시작하고 연도를 넘지 못하던 문제. 포트폴리오에 `plan_start`(ISO 주차, `portfolio.csv`의 선택 열)를 지정할 수 있고, 없으면 이번 주부터 시작합니다. 샘플 포트폴리오는 2026-W03을 유지합니다.
- 추가: 재생 평가기와 모델 추천(로드맵 6 완료, 마이그레이션 `0011_recommendations`). 워크플로 단계 하나를 빠른 모델로 데모 데이터에서 쪽당 `N`번 재생해, 단계 비용, 올바른 출력 비율, (리스크 단계는) 리스크 판정 정확도를 95% 부트스트랩 구간과 함께 비교하고 추천·추천 안 함·판단 불가로 판정합니다. approver가 승인하면 변경을 담은 초안이 저장되며, 저절로 게시되는 것은 없습니다. `ma-pmo replay`, `ma-pmo recommendation`, `/recommendations`, 비용 화면의 모델 추천.
- 추가: 단계별 모델 선택. 워크플로 단계에 `"model_tier": "fast"`를 주면 그동안 설정만 있고 쓰이지 않던 `LLM_MODEL_FAST`를 쓰고, 나머지는 `LLM_MODEL`을 그대로 씁니다. 워크플로 편집기의 모델 칸에서 고르며, 단계 표와 그래프에 표시되고, 원장의 모델별 비용으로 효과를 봅니다. Anthropic 모델에서는 시스템 프롬프트를 캐시 가능으로 표시합니다(`LLM_PROMPT_CACHE`, 기본 켬).
- 추가: 예산(마이그레이션 `0010_budgets`). 워크스페이스마다 월 예산과 실행 1회 예산을 두고, 각각 경고 금액과 한도(USD)를 정합니다. 경고 금액을 넘으면 한 번 알리고(`budget.warning` 이벤트), 한도를 넘으면 에이전트가 LLM 대신 결정론적 방식으로 동작해 실행은 성공하며, 그 사실이 표시됩니다(실행과 결과의 `budget_fallback`, 워크플로 화면의 표시, 비용 화면의 목록). 비용 화면, `ma-pmo budget`, `PUT /budgets/{month|run}`(admin)으로 정합니다.
- 추가: 비용 원장(로드맵 6, 마이그레이션 `0009_llm_calls`). 모든 LLM 호출을 실행, 단계, 에이전트, 모델, 토큰(캐시 읽기·쓰기 따로), USD와 함께 기록합니다. 가격은 버전이 있는 가격표(직접 지정한 `MA_PMO_PRICE_TABLE` 또는 고정된 LiteLLM 버전에 포함된 표)로 계산하며, 모르는 가격은 추정하지 않고 null로 두어 "가격 미상"으로 셉니다. **비용** 화면과 `GET /costs?by=model|agent|workflow|run|day`, 실행별 단계 비용 `GET /runs/{id}/costs`로 봅니다. [docs/COSTS.ko.md](docs/COSTS.ko.md) 참고.
- 추가: 워크플로 편집기(로드맵 5 완료). 워크플로 화면의 **편집**을 누르면 입력 양식에서 단계를 추가·삭제하고 순서를 바꾸며, 각 단계가 기다릴 단계와 매개변수를 정합니다. 입력하는 동안 서버 검증기가 검사하고 그래프가 바로 바뀌며, 사용 중인 버전의 필수 단계는 잠깁니다. **데모 데이터로 시험 실행**(`POST /workflows/dry-run`)은 초안을 임시 워크스페이스에서 샘플 포트폴리오로 실행하고 지웁니다. 실제 데이터, 승인, 알림은 건드리지 않으며, Jira·GitHub·Linear가 설정되어 있어도 데모 데이터를 읽습니다. 초안을 저장한 뒤 버전 표에서 게시합니다. 휴대폰에서는 읽기 전용입니다.
- 추가: 워크플로 버전(마이그레이션 `0008_workflow_versions`, 다른 테이블처럼 행 수준 보안 적용). 워크플로를 바뀌지 않는 **초안**으로 저장하고, `approver`나 `admin`이 **게시**하면 그 워크스페이스에서 실행됩니다. 모든 버전을 계속 볼 수 있고(워크플로 화면의 버전 표, `GET /workflows/{id}/versions[/{v}]`), 각 실행은 사용한 버전을 기록합니다(`GET /runs`의 `workflow_version`, 실행 메뉴에 표시). API(`POST /workflows/validate`, 422와 `detail.problems`), CLI(`ma-pmo workflow validate | draft | versions | publish`), 대시보드가 같은 검증기를 씁니다. 없는 에이전트·분류, 필수가 아닌 게이트 단계, 필수 단계를 빼거나 바꾸는 것을 거부하며, 게시할 때 다시 검사합니다. `/scenarios`, 시나리오 실행, MCP 도구는 사용 중인 버전을 씁니다.
- 추가: 워크플로 보기의 실시간 실행 상태. 실행을 고르면(또는 시나리오 결과의 **워크플로에서 보기**) 각 단계를 완료, 실행 중, 승인 대기, 실패, 시작 전으로 색칠하고, 표에 오류와 재시도 횟수를 보여 주며, 실행 중에는 2초마다 갱신합니다. 그래프는 그 실행이 저장한 워크플로 그대로이고, 지금 파일과 다르면 표시합니다. `GET /runs/{id}/workflow`로 받을 수 있고, `GET /runs`가 `workflow`를 받습니다.
- 추가: 워크플로 보기(로드맵 5, 읽기 전용). **워크플로** 화면이 각 워크플로를 병렬로 실행될 수 있는 단계별 열로 그리고, 기다리는 단계로 화살표를 잇고, 필수 단계(게이트)를 표시하며, 같은 단계를 표로도 보여 줍니다. 모든 단계에 키보드로 이동할 수 있고, 휴대폰에서는 목록 대신 메뉴를 씁니다. `GET /workflows`는 기본·사용자 워크플로(와 불러오지 못한 파일)를, `GET /workflows/{id}`는 각 단계의 실제 `needs`와 `level`을 돌려줍니다. 그래프 라이브러리는 추가하지 않았습니다.
- 추가: 대시보드 워크스페이스·포트폴리오 선택(사이드바). 호출자가 들어갈 수 있는 곳만 보여 주고, 고른 것을 기억하며, 모든 요청에 `X-Workspace`를 보냅니다. 대시보드의 현황, 리스크, 배분, 일정 산출, 게이트 심사, 목표 실행이 고른 포트폴리오를 따릅니다. `GET /workspaces`(호출자의 워크스페이스와 그곳의 역할, `X-Workspace` 불필요)와 `GET /portfolios`를 추가하고, `GET /risks`가 `scope`를 받습니다.
- 추가: Postgres 행 수준 보안(마이그레이션 `0007_row_level_security`). API 필터 뒤에서 데이터베이스가 직접 워크스페이스를 분리합니다. 트랜잭션마다 워크스페이스를 Postgres에 알리며, 다른 워크스페이스의 행은 보이지도 않고 쓸 수도 없습니다. 일반 역할에만 적용되므로 compose 파일과 Kubernetes 매니페스트는 이제 `postgres` 관리자로 Postgres를 띄우고, 데이터베이스를 소유한 일반 역할 `mapmo`를 만듭니다([deploy/README.ko.md](deploy/README.ko.md#postgres-역할), 기존 데이터베이스를 옮기는 방법 포함). CI는 Postgres 테스트를 그런 역할로 실행하고, compose Postgres에서 API 이미지를 띄워 확인합니다.
- 추가: 워크스페이스 멤버십. 할 수 있는 일을 워크스페이스마다 정합니다. 키에 `워크스페이스/역할`로 쓴 역할은 그곳에서만 적용되고, `ma-pmo workspace create | list | members | grant | revoke`로 멤버십을 데이터베이스에 둡니다(마이그레이션 `0006_memberships`). 역할이 없는 워크스페이스는 없는 워크스페이스와 똑같이 404입니다. 일반 역할은 계속 모든 곳에 적용되므로 기존 키는 그대로 동작합니다. `GET /auth/whoami`에 `workspace`가 추가됩니다.
- 변경: 역할이 하나도 없는 주체는 더 이상 읽을 수 없습니다. 역할 없이 `Principal(subject)`를 돌려주던 직접 만든 인증기는 모든 데이터를 읽을 수 있었지만, 이제는 멤버십이 없으면 접근할 수 없습니다.
- 추가: 워크스페이스 격리. 요청은 `X-Workspace`로 지정한 워크스페이스에서 실행됩니다(CLI, MCP, 백그라운드 작업은 `MA_PMO_WORKSPACE`). 모든 ORM 조회, 조인, 서브쿼리가 자동으로 걸러지고 새 행도 그 워크스페이스에 생깁니다. 다른 워크스페이스의 id는 찾을 수 없습니다(`POST /approvals/{id}`는 없는 승인에 400 대신 404). 두 번째 워크스페이스를 채워 모든 테이블과 GET 경로를 검사하는 테스트가 있으며, 새 테이블이나 경로는 검사에 넣기 전까지 실패합니다.
- 추가: 스키마에 워크스페이스(마이그레이션 `0005_workspaces`). 모든 행에 `workspace_id`가 있고, 포트폴리오·프로젝트·태스크·자원·지식 id는 워크스페이스 안에서만 고유합니다. 복합 외래 키로 다른 워크스페이스의 행을 가리킬 수 없습니다. 기존 데이터는 `default` 워크스페이스로 옮겨지며, 워크스페이스 하나만 쓰면 달라지는 것이 없습니다.
- 추가: `MA_PMO_DEFAULT_PORTFOLIO`로 호출자가 지정하지 않을 때 쓸 포트폴리오를 정합니다. `GET /allocations`는 `scope`를 받습니다.

### [0.5.0] - 2026-11-07

- 실행기 통합(`ma_pmo/core/executor.py`): 시나리오와 목표 모두 `WorkflowSpec`을 LangGraph 그래프로 컴파일해 실행합니다. `needs`대로 실행되어 독립 단계는 병렬로, 합류 단계는 기다렸다가 돕니다. `/orchestrate`에 `pause_on_gate`, 응답의 `status`, 장애 후 재개가 추가됩니다. 실행은 시작할 때의 워크플로를 유지합니다.
- 시나리오 20개를 데이터(`ma_pmo/fixtures/workflows.json`)로 옮겨 `WorkflowSpec`으로 검증(단계 중복, 없는 의존, 순환). 두 언어의 golden trace로 결과를 고정합니다. 내 워크플로는 `MA_PMO_WORKFLOWS_DIR`의 JSON으로 추가하며 플러그인 에이전트도 쓸 수 있습니다.
- 에이전트 플러그인([docs/PLUGINS.ko.md](docs/PLUGINS.ko.md)): 외부 패키지가 `ma_pmo.agents` entry point로 에이전트를 추가하고, 안정 API `ma_pmo.sdk` 위에 만들며, `assert_agent_contract`로 스스로 검사합니다. `ma-pmo agents`, `GET /agents`로 확인하고, 불러오지 못한 플러그인은 알리고 건너뜁니다. 예제 패키지는 `examples/agent-plugin`.
- 작업자 에이전트를 `ma_pmo/agents/registry.py`(`AgentSpec`) 한 곳에 선언. 라우팅, 그래프, 시나리오, 오케스트레이터 프롬프트가 여기서 읽고, 에이전트는 처음 쓸 때 만들어집니다.
- 수정: Postgres 세션을 UTC로 고정. 서버 시간대가 다르면 모든 시각이 밀렸습니다(Asia/Seoul에서 9시간). 승인 지연 측정이 왜곡되던 문제입니다.
- 수정: API 이미지를 `pyproject.toml`로 설치하고 Python 3.11을 유지. 3.15는 slim 이미지에서 `tiktoken`을 빌드할 수 없고, 손으로 관리하던 의존성 목록에 `alembic`이 빠져 있었습니다.
- 승인이 실제로 실행을 멈출 수 있습니다: `POST /scenarios/{id}/run?pause_on_gate=true`는 게이트에서 대기하고(`waiting_approval`), 승인하면 다음 단계부터 이어 가며 반려하면 취소됩니다. 기본 동작은 그대로입니다.
- 복구: 프로세스가 죽은 실행은 `interrupted`로 표시되고 `POST /runs/{id}/resume`으로 이어 갑니다. 끝난 단계는 재사용하고, 임대(lease)가 실행을 한 프로세스에만 주며, 재시도해도 같은 메시지·KPI가 두 번 쓰이지 않습니다.
- Postgres 정식 지원: `ma-pmo[postgres]`로 LangGraph 체크포인트를 같은 DB에 저장해 재시작 후에도 유지하고, 복제본이 동시에 시작해도 마이그레이션이 잠금으로 순서를 지키며, CI에서 전체 테스트를 Postgres 16으로 실행합니다.
- CI가 API 이미지를 빌드하고 `/health`를 확인합니다.
- 실행 기록: 시나리오와 오케스트레이션 실행이 에이전트 단계와 함께 저장되고(`GET /runs`, `GET /runs/{id}`, 응답의 `run_id`), 메시지·승인·KPI가 해당 실행에 연결됩니다. 기존 동작은 바뀌지 않습니다.
- 스키마 마이그레이션(Alembic, 패키지에 포함): `ma-pmo db upgrade`, `ma-pmo db status`. 새 데이터베이스도 마이그레이션으로 만들고, 0.4 이하 데이터베이스는 자동으로 인식해 데이터를 유지한 채 이어받습니다.

### [0.4.0] - 2026-11-05

- API 인증 미들웨어([docs/AUTH.ko.md](docs/AUTH.ko.md)): `MA_PMO_AUTH_MODE=off|api_key|custom`(기본 `off`), 역할(`viewer`, `operator`, `approver`, `admin`)이 있는 API 키, 경로별 권한 정책, SSO/OIDC·프록시 헤더용 인증기 플러그인, `GET /auth/whoami`.
- 대시보드는 `NEXT_PUBLIC_API_KEY`가 있으면 `X-API-Key`로 보냅니다.
- GitHub·Linear 트래커([docs/INTEGRATIONS.ko.md](docs/INTEGRATIONS.ko.md)): `MA_PMO_INTEGRATIONS=github`(`GITHUB_REPOS`, 선택 `GITHUB_TOKEN`) 또는 `linear`(`LINEAR_API_KEY`, `LINEAR_TEAM_KEYS`). Jira·GitHub·Linear가 같은 프로젝트 규칙(`ma_pmo/integrations/mapping.py`)을 공유.
- A7 벡터 검색([docs/INTEGRATIONS.ko.md](docs/INTEGRATIONS.ko.md)): `MA_PMO_RETRIEVER=vector`(오프라인 문자 n-gram 벡터) 또는 `MA_PMO_EMBEDDING_MODEL`로 LiteLLM 임베딩 모델 사용, 모델에 연결할 수 없으면 어휘 검색으로 대체. `ma-pmo eval --retrieval`로 영어·한국어 라벨 질의 14개의 recall@k·MRR 측정(어휘 MRR 0.774 → 벡터 0.964). 기본값은 어휘 검색 유지.
- A3용 자원 캘린더([docs/INTEGRATIONS.ko.md](docs/INTEGRATIONS.ko.md)): `MA_PMO_CALENDAR_DIR`에 사람별 `<resource_id>.ics`를 두면 바쁜 시간(월~금, 하루 최대 8시간, 종일 일정은 하루 전체, 한가함·취소 일정 제외)을 주간 가용 시간에서 빼고 배정하며, 활용률도 실제 가용 시간 기준으로 계산. 기존 미구현 스텁 대체, 설정하지 않으면 결과 동일.
- HITL 게이트의 확신도 보정 측정(`ma_pmo/eval/calibration.py`): A4 리스크 경보(레이블 대비)와 처리된 승인으로 ECE, Brier 점수, 구간별 신뢰도, 확신도 값 종류를 계산하고, 기준값별 검토 대상과 빠져나간 오류를 표로 보여 줌. `ma-pmo eval`, `GET /eval`(`calibration`), 보고서 4절.
- OpenTelemetry 추적([infra/otel](infra/otel/README.md)), extra `ma-pmo[otel]`, `OTEL_ENABLED=true`일 때만 동작: 시나리오 실행마다 트레이스 하나(`invoke_workflow` → `invoke_agent` → `chat`), GenAI 시맨틱 규약 속성, 실패한 LLM 호출은 오류로, 대체 경로 사용은 `ma_pmo.fallback`으로 표시. 로컬 확인용 Jaeger compose 파일.
- MCP 서버([docs/MCP.ko.md](docs/MCP.ko.md)): `ma-pmo mcp`(stdio, extra `ma-pmo[mcp]`)로 포트폴리오 현황, CPM 일정, 리스크, 승인 대기, 시나리오 목록·실행, H1~H5 판정, 과거 교훈 도구 8개 제공. 승인은 도구로 제공하지 않음.
- 교육 과정: 8강 "에이전트 운영하기: 신원, 추적, 보정"(영어·한국어), 실습 5 "MCP 도구 만들기"(`mcp` extra 필요)와 실습 6 "승인 게이트 보정하기"(시작 코드·정답·채점), 3·4·5·7강에 추적·인증·보정·검색 품질·새 트래커·MCP 안내 추가.
- 대시보드: 평가 화면에 확신도 보정(기준값 표 포함)과 A7 검색 품질, 연동 화면에 플랫폼 상태(인증·추적·검색·캘린더·MCP)와 실제로 넣을 환경 변수 이름, 상단 바에 인증 꺼짐 경고. 새 API `GET /system`, `GET /eval/retrieval`. README 스크린샷과 데모 GIF 갱신.
- `GET /eval`은 기본적으로 빈 데이터베이스일 때만 KPI를 채우므로, 평가 화면을 열 때마다 승인 대기가 새로 생기지 않음.
- 보안: 인증이 켜져 있으면 HITL 승인 기록에는 인증된 사용자가 남고, 요청 본문의 `approver`는 무시됩니다.

### [0.3.0] - 2026-11-05

- 교육 과정 "MA-PMO로 배우는 하네스 엔지니어링"([docs/learn](docs/learn/README.ko.md)): 영어·한국어 강의 7개, 실습 4개(알림 플러그인, 데이터 고치기, 제거 실험, 나만의 트래커)와 시작 코드·정답·자동 채점.
- `ma-pmo learn list | scenarios | start N | check N` 명령(`--solution`으로 정답 복사·채점).
- 모든 실습 정답은 통과하고 손대지 않은 시작 코드는 실패하는지 CI에서 검사.
- `AGENTS.md`: 기여자와 AI 코딩 도구를 위한 저장소 규칙.

### [0.2.0] - 2026-11-04

- 보안: 평가 양식 업로드(`POST /templates/validate`)가 zip 안 경로를 저장 경로에 쓰지 않도록 수정.
- 플러그인 연동 추가: Slack·범용 웹훅 알림, Jira Cloud 데이터 연결, 외부 패키지용 `ma_pmo.integrations` entry point. `MA_PMO_INTEGRATIONS`로 켭니다([docs/INTEGRATIONS.ko.md](docs/INTEGRATIONS.ko.md)).
- 연동 이벤트: 승인 요청·승인 처리·고위험 리스크·게이트 미통과·보고서 생성.
- `GET /integrations`, `POST /integrations/{name}/test` API.
- smoke·regression 테스트(`make test-smoke`, `make test-regression`)를 CI에서 단계별로 실행.
- 에이전트·API·평가 하네스가 설정된 데이터 연동을 사용(없으면 데모 데이터).
- 관리자 스타일 대시보드: 그룹형 사이드바(승인 대기 배지), API 상태·언어 전환 상단 바, 모바일 메뉴, 라이트/다크 테마, 새 **평가**(판정·보고서·데이터 양식 다운로드/검사)와 **연동**(상태·테스트 전송) 화면.
- 평가 템플릿 생성기: 조직 데이터 입력 양식(`ma-pmo template data`)·검사(`validate`)·실데이터 평가(`ma-pmo eval --data`), 판정이 담긴 평가 보고서(`ma-pmo template report`, `GET /eval/report`), 실험 뼈대 생성(`ma-pmo harness new`).

### [0.1.0] - 2026-10-29

첫 공개 릴리스.

#### 추가
- 7개 실동작 에이전트: A1 오케스트레이터, A2 계획(CPM), A3 자원, A4 리스크, A5 보고, A6 거버넌스(스테이지 게이트 G1~G4), A7 지식(출처 인용 강제 RAG).
- 오프라인 동작: 모든 LLM 단계에 결정론적 폴백이 있어 API 키 없이 전체 파이프라인 동작. LiteLLM 경유 LLM 경로(Anthropic 또는 로컬 Ollama).
- 구조화 `.v1` 메시지 프로토콜, append-only 감사 로그, Human-in-the-loop 승인 큐.
- 5축 KPI 텔레메트리(시간·자원·전달·리스크·비용), H1~H5 검증 하네스, ablation 지원 실험 하네스.
- 20개 생애주기 시나리오(계획 → 수행 → 완료 → 인사이트)와 논문용 Markdown 내보내기.
- 영어/한국어 지원: 대시보드(언어 토글), API 응답(`?lang=`, `Accept-Language`), 보고서·LLM 출력(`MA_PMO_LANG`). 교훈 코퍼스도 두 언어로 제공.
- KPI·차트·시나리오·승인 큐를 갖춘 Next.js 대시보드.
- `ma-pmo` CLI(`init-db`, `serve`, `eval`, `harness`)와 PyPI 패키징.
- Docker Compose·Kubernetes 매니페스트.
- 듀얼 라이선스(AGPL-3.0-or-later + 상업용), 상표 정책, 인용 메타데이터, 커뮤니티 문서.

#### 변경
- Python 모듈을 최상위 패키지 대신 `ma_pmo` 패키지(`ma_pmo.core`, `ma_pmo.agents` 등) 아래로 이동.
- 게이트 ID를 `G1-initiation`, `G2-planning`, `G3-execution`, `G4-closure`로 변경. 기존 한글 ID도 계속 인식.

#### 수정
- 대시보드 진척률 막대가 채워지지 않던 문제.
