# API authentication

**English | [한국어](AUTH.ko.md)**

The API ships with authentication **off**, so the demo and the dashboard work right after
install. Before anyone else can reach the API — especially the approval endpoint — turn it on.

## Modes

| `MA_PMO_AUTH_MODE` | Who is the caller | Use for |
|---|---|---|
| `off` (default) | an anonymous user with every role | local development and demos |
| `api_key` | the owner of the key in `MA_PMO_API_KEYS` | small teams, scripts, CI, MCP clients |
| `custom` | whatever your authenticator returns | SSO/OIDC, JWT, an identity-aware proxy |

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

`GET /workspaces` lists the workspaces the caller can enter, with their roles in each; it needs
credentials but no `X-Workspace`. `GET /portfolios` lists the portfolios of the request's
workspace. The dashboard uses both for its workspace and portfolio switcher in the sidebar, and
sends the chosen workspace as `X-Workspace`.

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
