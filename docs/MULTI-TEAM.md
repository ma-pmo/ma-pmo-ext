# Running MA-PMO for several teams

**English | [한국어](MULTI-TEAM.ko.md)**

One MA-PMO installation can serve several teams, departments or clients. Each gets a
**workspace**: its own projects, approvals, decision log, budget, policy and audit records, kept
apart by the API and, on Postgres, by the database itself. This page puts the pieces together in
the order an organisation usually sets them up. Each step links to the page with the details.

| Step | What | Details |
|---|---|---|
| 1 | Run it on Postgres, as an ordinary database role | [deploy/README.md](../deploy/README.md#postgres-roles) |
| 2 | Sign people in at your identity provider | [AUTH.md](AUTH.md#oidc-sign-in) |
| 3 | Create a workspace per team and give out roles | [AUTH.md](AUTH.md#organisation-screen) |
| 4 | Set each workspace's budget and policy | [COSTS.md](COSTS.md#budgets), [GUARDRAILS.md](GUARDRAILS.md#policy) |
| 5 | Watch usage per workspace, set retention | [AUTH.md](AUTH.md#usage-and-cost) |
| 6 | Audit: evidence packs, decision log | [GUARDRAILS.md](GUARDRAILS.md#evidence-pack) |
| 7 | Check which license fits how you run it | [COMMERCIAL_LICENSE.md](../COMMERCIAL_LICENSE.md) |

## 1. Database and deployment

Use Postgres, not the default SQLite file, as soon as more than one team shares the
installation:

- Row-level security (migration `0007`) is the second line that keeps workspaces apart. It only
  works when the API connects as an **ordinary role that owns the database**, not a superuser or
  a `BYPASSRLS` role. The Compose file and `deploy/k8s/20-postgres.yaml` set this up; check with
  `SELECT rolsuper FROM pg_roles WHERE rolname = current_user` (must be `f`).
- With Postgres you can run several API replicas: checkpoints live in the database and a lease
  gives each run to one process. With SQLite, run one.
- Upgrades: back up, install the new version, run `ma-pmo db upgrade` once before rolling out the
  replicas.

```bash
DB_URL=postgresql+psycopg://mapmo:<password>@postgres:5432/mapmo docker compose --profile postgres up
```

## 2. Sign-in and roles

Set `MA_PMO_AUTH_MODE=oidc` so people sign in to the dashboard at your identity provider
(Keycloak, Entra ID, Okta, Google and other OpenID Connect providers). Map the provider's groups
to roles, either everywhere or in one workspace:

```bash
MA_PMO_AUTH_MODE=oidc
MA_PMO_OIDC_ISSUER=https://idp.example.com/realms/pmo
MA_PMO_OIDC_AUDIENCE=ma-pmo
MA_PMO_OIDC_ROLE_MAP="pmo-admins=admin,finance=acme/viewer+beta/viewer,acme-leads=acme/approver"
```

The roles are `viewer`, `operator`, `approver` and `admin`. Who can do what:

| Who | How they get it | Can |
|---|---|---|
| organisation admin | `admin` with no workspace (`pmo-admins=admin`) | everything, in every workspace; create workspaces; see usage across them |
| workspace admin | `acme/admin`, or a stored membership | that workspace's members, budget, policy and retention |
| approver | `acme/approver` | approve and reject in that workspace |
| viewer | `acme/viewer` | read that workspace |

Give plain roles (no workspace) only to people and systems trusted with every workspace. In
`oidc` mode the API accepts only tokens from your provider, not API keys. If robots or CI jobs
need the API with keys as well, write a [custom authenticator](AUTH.md#custom-authenticator) that
accepts both. The `curl` examples below use an API key; with OIDC send
`Authorization: Bearer <ID token>` instead.

## 3. Workspaces and members

Create one workspace per team or client, on **Admin → Organisation** or from the command line.
Members stored here are added to what sign-in gives, and every grant or revoke is a `membership`
record in that workspace's decision log.

```bash
ma-pmo workspace create acme --name "Acme"
ma-pmo workspace grant acme ana@example.com approver
ma-pmo workspace members acme
```

A person with no role in a workspace gets the same 404 as for one that does not exist, so teams
cannot see each other's workspace names. A workspace admin cannot remove their own `admin` role,
so a workspace does not lose its last admin by accident.

## 4. Budgets and policy per workspace

Each workspace has its own monthly and per-run budget (a warning and a hard limit in USD) and its
own versioned policy: guardrail modes, tolerances, the stop switch and retention. Past a hard
limit, LLM calls stop and agents carry on with their deterministic fallbacks, so one team's
overspend does not stop its work or touch another team's budget.

```bash
MA_PMO_WORKSPACE=acme ma-pmo budget set month --warn 40 --limit 50
MA_PMO_WORKSPACE=acme ma-pmo budget show
```

The policy is changed on the Policy page (switch to the workspace first) or with
`PUT /policy` and `X-Workspace: acme`; each change is a new version with who made it.

## 5. Usage, chargeback and retention

The **Usage and cost** card on the Organisation screen shows each workspace's runs, LLM calls,
tokens and cost by month. Its CSV has one line per workspace and month, ready for a chargeback:

```bash
curl -H "X-API-Key: <admin key>" "localhost:8000/org/usage?months=12&format=csv" > usage.csv
```

Each workspace can also set how long it keeps its guardrail log, notification log and cost
ledger (at least 180 days; nothing is deleted by default). Deleting is a separate step, for
example a nightly job:

```bash
ma-pmo retention apply --all --yes
```

## 6. Audit

Per workspace and period, the evidence pack gathers the policy in force and its versions, the
guardrail results, tolerance exceptions, approvals with their reasons and one line per run,
mapped to NIST AI RMF, ISO/IEC 42001 and the EU AI Act. The decision log holds every gate,
approval, membership, budget, policy and retention change with who made it.

```bash
MA_PMO_WORKSPACE=acme ma-pmo evidence --since 2026-11-01 --format md --out acme-pack.md
```

## 7. Licensing

MA-PMO is under the [AGPL-3.0-or-later](../LICENSE), with a separate commercial license. How you
run it for several teams decides which one fits. This is a summary; the
[LICENSE](../LICENSE) text and [COMMERCIAL_LICENSE.md](../COMMERCIAL_LICENSE.md) govern, and
neither this page nor that one is legal advice.

| How you run it | Usually |
|---|---|
| for your own organisation's teams, unmodified | AGPL, free |
| for your own organisation's teams, modified | AGPL, free; the people using your modified version over the network must be able to get its source (set `MA_PMO_SOURCE_URL` so the dashboard and the API docs link to it) |
| for outside clients, with your changes, connectors or integrations kept private | commercial license |
| as a hosted service or inside a closed product | commercial license |
| when you need warranties, indemnification or support by contract | commercial license |

If you are not sure which case you are in, see [COMMERCIAL_LICENSE.md](../COMMERCIAL_LICENSE.md)
for how to ask.
