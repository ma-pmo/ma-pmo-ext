# API authentication

**English | [한국어](AUTH.ko.md)**

The API ships with authentication **off**, so the demo and the dashboard work right after
install. Before anyone else can reach the API — especially the approval endpoint — turn it on.

To run one installation for several teams or clients, start with
[MULTI-TEAM.md](MULTI-TEAM.md): it puts workspaces, sign-in, budgets, usage, retention and
licensing in order.

## Modes

| `MA_PMO_AUTH_MODE` | Who is the caller | Use for |
|---|---|---|
| `off` (default) | an anonymous user with every role | local development and demos |
| `api_key` | the owner of the key in `MA_PMO_API_KEYS` | small teams, scripts, CI, MCP clients |
| `oidc` | the person signed in at your identity provider | an organisation with SSO (Keycloak, Google, Entra ID, Okta, …) |
| `custom` | whatever your authenticator returns | JWT, an identity-aware proxy, anything else |

A misconfigured mode stops the API at startup with a clear error, instead of running open by
accident.

## Read-only demo

`MA_PMO_READ_ONLY=true` turns any mode into a public demo: every caller is a `viewer`, even with
an admin key, and every request that would change something (approvals, agent and scenario
runs, the stop switch, policy, budgets, roles, RAID edits, workflow drafts, webhooks) answers
`403`. `POST /templates/validate` and `POST /workflows/validate` stay open because they store
nothing. `/system` and `/auth/whoami` report `read_only`, and the dashboard shows a
**Read-only demo** badge. The public demo runs this way: [deploy/demo](../deploy/demo/README.md).

## Roles

| Role | Can |
|---|---|
| `viewer` | read everything (`GET`) |
| `operator` | read, run agents and scenarios, save workflow drafts, send webhooks (`POST`) |
| `approver` | read, approve or reject HITL decisions (`POST /approvals/{id}`), publish workflow versions (`POST /workflows/{id}/versions/{v}/publish`), decide model recommendations (`POST /recommendations/{id}/approve\|reject`) |
| `admin` | everything, including integration test sends and LLM budgets (`PUT /budgets/{kind}`) |

Every role can read. A key can hold several roles: `operator+approver`. `/health`, `/docs`,
`/redoc`, `/openapi.json` and CORS preflight requests are always public.

When auth is on, **the approver recorded on a decision is the authenticated user**. The
`approver` field in the request body is ignored, so nobody can sign in someone else's name.

## API keys

```bash
openssl rand -hex 24          # make a key per person or system
```

```bash
MA_PMO_AUTH_MODE=api_key
MA_PMO_API_KEYS=alice:approver:<key1>,ci-bot:operator:<key2>,dash:viewer+approver:<key3>
```

Each entry is `name:role+role:key`; a role written `workspace/role` applies only in that
workspace (see [Workspaces](#workspaces)). Keys must be at least 16 characters and unique. Send one
with either header:

```bash
curl -H "Authorization: Bearer <key>" localhost:8000/kpi
curl -H "X-API-Key: <key>" localhost:8000/auth/whoami     # who am I, which roles
```

Rotate a key by adding the new entry, switching the client, then removing the old entry and
restarting the API.

## Dashboard

Set `NEXT_PUBLIC_API_KEY` for the dashboard (`apps/web`) to a key with `viewer` (and
`approver`, if people approve from it). The key is visible to anyone who can open the
dashboard, so keep the dashboard on a private network or behind your SSO proxy. Plain links in
the dashboard (HTML report, template downloads) cannot send the header; open them through the
same proxy.

## Workspaces

Every request runs in one workspace: the `X-Workspace` header, or `MA_PMO_WORKSPACE` (default
`default`) when it is absent. All data is filtered by it automatically, and ids from another
workspace are not found.

What a caller may do there is the sum of three sources:

| Source | Example | Applies |
|---|---|---|
| a plain role on the key | `ci-bot:operator:<key>` | in every workspace |
| a `workspace/role` on the key | `bob:acme/viewer+acme/approver:<key>` | in `acme` only |
| a membership in the database | `ma-pmo workspace grant acme bob approver` | in `acme` only |

A caller with no role in a workspace gets the same 404 as for a workspace that does not exist,
so strangers cannot tell which workspaces exist. On Postgres the database enforces the same
separation with row-level security (see [deploy/README.md](../deploy/README.md#postgres-roles)). Approving needs `approver` in the approval's
workspace. Give plain roles only to people and systems trusted with every workspace.

```bash
ma-pmo workspace create acme --name "Acme"
ma-pmo workspace grant acme bob approver     # bob = the key name or authenticator subject
ma-pmo workspace members acme
ma-pmo workspace revoke acme bob approver
curl -H "X-API-Key: <bob's key>" -H "X-Workspace: acme" localhost:8000/approvals
```

### Organisation screen

**Admin → Organisation** in the dashboard (`/org`) puts every workspace in one place: its stored
members and admins, this month's spend against the monthly limit, the policy version in force and
the stop switch. Buttons open a workspace's members, or switch to it on the Costs or Policy page
to change its budget or policy. A card at the bottom shows where roles come from: the auth mode,
and for OIDC the issuer and each group with the roles it gives, or for API keys each key's name
and roles (never the key).

| What | Who |
|---|---|
| see every workspace, create one, see where roles come from | an organisation admin: `admin` with no workspace (a plain role, or an OIDC group mapped to `admin`) |
| grant and revoke members of one workspace | an organisation admin, or someone who is `admin` in that workspace |

A workspace admin cannot remove their own `admin` role there (ask another admin), so a
workspace cannot lose its last stored admin by accident. Every grant and revoke is a
`membership` record in that workspace's decision log, with who made it. The same API:

```bash
curl -H "X-API-Key: <admin key>" localhost:8000/org/workspaces
curl -H "X-API-Key: <admin key>" -H "content-type: application/json" \
     -d '{"principal": "ana@example.com", "role": "approver"}' localhost:8000/org/workspaces/acme/members
curl -X DELETE -H "X-API-Key: <admin key>" \
     "localhost:8000/org/workspaces/acme/members?member=ana@example.com&role=approver"
```

### Usage and cost

The **Usage and cost** card on the same screen shows, for organisation admins, what each workspace
spent on LLM calls month by month (last 3, 6 or 12 months), with its runs and tokens; hover a month
for its runs, calls and spend outside runs. Spend from dry runs and replays is counted apart, so
the figures are what real runs cost. Calls with no known price are counted as unpriced, not as
zero. **CSV** downloads one line per workspace and month, for a spreadsheet or a chargeback:

```bash
curl -H "X-API-Key: <admin key>" "localhost:8000/org/usage?months=6"
curl -H "X-API-Key: <admin key>" "localhost:8000/org/usage?months=12&format=csv" > usage.csv
```

### Retention

Each workspace sets how long it keeps its high-volume audit records: the guardrail log
(`guardrail_checks`), the notification log (`communications`) and the cost ledger (`llm_calls`;
summaries and budgets for older months go with it). Nothing is deleted by default: a kind with no
period is kept for ever. A period is at least 180 days, so the guardrail log covers at least six
months (the EU AI Act asks deployers of high-risk systems to keep logs at least that long,
Art. 26(6); this is a floor, not legal advice). Decision records, approvals, policy versions and
runs are never deleted.

The periods are part of the workspace's policy, so setting them is an admin's job and makes a new
policy version. Deleting is a separate step that someone runs: the **Retention** card on the
Organisation screen shows how many records are past their period and deletes them after a
confirmation, and each deletion is a `retention` record in the decision log with the counts.

```bash
curl -X PUT -H "X-API-Key: <admin key>" -H "X-Workspace: acme" -H "content-type: application/json" \
     -d '{"periods": {"guardrail_checks": 365, "communications": 180}}' localhost:8000/retention
curl -X POST -H "X-API-Key: <admin key>" -H "X-Workspace: acme" localhost:8000/retention/apply              # counts only
curl -X POST -H "X-API-Key: <admin key>" -H "X-Workspace: acme" "localhost:8000/retention/apply?dry_run=false"
ma-pmo retention show --all
ma-pmo retention apply --all          # counts only
ma-pmo retention apply --all --yes    # deletes, e.g. from a nightly cron job
```

`GET /workspaces` lists the workspaces the caller can enter, with their roles in each; it needs
credentials but no `X-Workspace`. `GET /portfolios` lists the portfolios of the request's
workspace. The dashboard uses both for its workspace and portfolio switcher in the sidebar, and
sends the chosen workspace as `X-Workspace`.

## OIDC sign-in

With `MA_PMO_AUTH_MODE=oidc` people sign in to the dashboard at your identity provider, and the
groups they have there decide their roles. Install the extra first: `pip install 'ma-pmo[oidc]'`
(the Docker image has it).

```bash
MA_PMO_AUTH_MODE=oidc
MA_PMO_OIDC_ISSUER=https://sso.example.com/realms/pmo      # the provider's issuer URL
MA_PMO_OIDC_AUDIENCE=ma-pmo-dashboard                       # the dashboard's client id
MA_PMO_OIDC_ROLE_MAP=pmo-admins=admin,pmo-staff=viewer+operator,acme-approvers=acme/approver
# MA_PMO_OIDC_GROUPS_CLAIM=groups        # a dotted path works: realm_access.roles
# MA_PMO_OIDC_SUBJECT_CLAIM=email        # who the person is in records and memberships
# MA_PMO_OIDC_SCOPE=openid email profile
```

How it works:

- **The dashboard** reads the issuer and client id from `GET /auth/config` (public, no secrets)
  and shows a **Sign in** card. It uses the authorization code flow with PKCE as a public client,
  so the dashboard holds no client secret. The ID token is kept in the tab's `sessionStorage`
  and sent as `Authorization: Bearer`. When it runs out, the dashboard uses the refresh token if
  the provider gave one, and otherwise asks the person to sign in again.
- **The API** checks every token itself: signed by a key from the issuer's published key set
  (RS*, PS*, ES* or EdDSA; never HS* or `none`), `iss` equal to the issuer, `aud` containing the
  client id, not expired (60 seconds of clock skew allowed). It re-reads the key set when a token
  names a new key, so key rotation needs no restart. A bad token, or a provider it cannot reach,
  is a `401`, never a `500`.
- **Roles** come from `MA_PMO_OIDC_ROLE_MAP`: `group=role+role`, with `workspace/role` for one
  workspace, exactly as for API keys. Keycloak's full group paths (`/pmo-admins`) match the bare
  name. Groups that are not in the map give nothing. Memberships stored with `ma-pmo workspace
  grant acme ana@example.com approver` are added on top. Someone with no role anywhere sees
  "signed in, but no access" and can sign out.
- **Records** name the person by the subject claim (default `email`): approvals, decisions and
  the audit trail show who signed in, never a name sent in a request body.

Register the dashboard at the provider as a public client (no secret) with the redirect URI
`https://<dashboard>/auth/callback`, the web origin `https://<dashboard>`, PKCE S256, and the
post-logout redirect URI `https://<dashboard>/`. Make the provider put the groups in the ID
token: in Keycloak, a *Group Membership* mapper on the client with *Full group path* off and
*Add to ID token* on. Providers without groups in the ID token (Google, for example) can still
be used: leave the role map to a placeholder group and grant people with `ma-pmo workspace
grant`.

Tested on 2026-12-14 with two providers on one machine, the API and dashboard of this change:

| | Keycloak 24.0.5 | node `oidc-provider` 8.8.1 |
|---|---|---|
| ID token algorithm | RS256 | ES256 |
| sign-in, return to the page you were on, sign-out at the provider | pass | pass |
| `pmo-staff` + `acme-approvers`: viewer+operator everywhere, approver in `acme` only; approving in `default` refused (403) | pass | pass |
| `pmo-admins`: admin; the approval recorded under the signed-in email, not the name sent in the body | (not run) | pass |
| no mapped group: no access in any workspace, a "no access" card with sign-out | pass | (not run) |
| a token with a changed signature refused (401) | (unit tests) | pass |

The unit tests (`tests/test_oidc.py`) add: another audience or issuer, an expired token or one
without `exp`, a forged signature, an HS256 token, key rotation, and an unreachable provider.

## Custom authenticator

```python
# my_company/auth.py
from ma_pmo.api.auth import Principal

class GatewayAuth:
    """Trusts the user header set by an identity-aware proxy in front of the API."""

    def authenticate(self, request):
        user = request.headers.get("x-forwarded-user")
        if not user:
            return None
        roles = {"viewer", "approver"} if user.endswith("@pmo.example.com") else {"viewer"}
        return Principal(user, frozenset(roles))

def factory(settings):
    return GatewayAuth()
```

```bash
MA_PMO_AUTH_MODE=custom
MA_PMO_AUTHENTICATOR=my_company.auth:factory
```

Only trust a forwarded header when the API is reachable *only* through that proxy.

Roles in `Principal(subject, roles)` apply in every workspace; pass
`memberships={"acme": frozenset({"approver"})}` for roles in one workspace. Database
memberships for `subject` are added on top. A principal with no roles at all has no access.

## In code

- `ma_pmo/api/auth.py` — `AuthMiddleware`, `required_role()` (route policy), `Principal`,
  `ApiKeyAuthenticator`, `build_authenticator()`.
- In a handler, take the caller with `principal: CurrentPrincipal`.
- Tests: `tests/test_auth.py`.
