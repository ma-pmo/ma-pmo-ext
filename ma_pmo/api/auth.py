# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""API authentication and role checks.

Off by default so the demo and the dashboard work out of the box. Turn it on with
`MA_PMO_AUTH_MODE`:

- `off`      — every request is an anonymous user with all roles (development only).
- `api_key`  — keys from `MA_PMO_API_KEYS`, sent as `Authorization: Bearer <key>` or
               `X-API-Key: <key>`. Format: `name:role+role:key`, comma-separated, e.g.
               `alice:approver:2f9c…,ci-bot:operator:8a1d…`. A role written `workspace/role`
               applies only there: `bob:acme/viewer+acme/approver:7e4b…`.
- `oidc`     — sign-in at the organisation's identity provider (roadmap 18, `api/oidc.py`): the
               dashboard sends the ID token; groups become roles via `MA_PMO_OIDC_ROLE_MAP`.
- `custom`   — your own authenticator (OIDC, JWT, a gateway header, …) loaded from
               `MA_PMO_AUTHENTICATOR=package.module:factory`; `factory(settings)` returns an
               object with `authenticate(request) -> Principal | None`.

Roles: `viewer` (read), `operator` (run agents and scenarios), `approver` (resolve HITL
approvals), `admin` (everything, including integration tests). Every role can read.

Read-only (`MA_PMO_READ_ONLY=true`, for a public demo): on top of any mode, every caller is
a viewer. Reads work; anything that changes data, runs agents or scenarios, or flips the stop
switch answers 403. Only the checks that change nothing stay open (`READ_ONLY_OPEN`).

Workspaces: a request runs in the workspace named by `X-Workspace` (else `MA_PMO_WORKSPACE`).
The caller's roles there are their roles everywhere, plus `workspace/role` grants, plus
memberships in the database (`ma-pmo workspace grant`). With none, the workspace answers 404,
exactly as if it did not exist.
"""
from __future__ import annotations

import hmac
import importlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Annotated, Protocol

from fastapi import Depends, Request
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from ma_pmo.core import workspace
from ma_pmo.core.config import Settings
from ma_pmo.core.i18n import tr
from ma_pmo.core.workspace import ROLES

PUBLIC_PATHS = {"/health", "/auth/config", "/docs", "/docs/oauth2-redirect", "/redoc",
                "/openapi.json"}
# about the caller, not about a workspace: authenticated, but no workspace is picked
ACCOUNT_PATHS = {"/workspaces", "/org"}
ACCOUNT_PREFIX = "/org/"  # the organisation's admin view (roadmap 18): checks roles itself
MIN_KEY_LENGTH = 16
# POSTs that only check what they are sent and store nothing: open in read-only mode too
READ_ONLY_OPEN = {"/templates/validate", "/workflows/validate"}


@dataclass(frozen=True)
class Principal:
    subject: str
    roles: frozenset[str] = field(default_factory=frozenset)  # in every workspace
    memberships: Mapping[str, frozenset[str]] = field(default_factory=dict)  # workspace -> roles

    def has(self, role: str) -> bool:
        """Any role can read; holding none means no access at all."""
        if "admin" in self.roles or role in self.roles:
            return True
        return role == "viewer" and bool(self.roles)

    def in_workspace(self, workspace_id: str, granted: frozenset[str] = frozenset()) -> Principal:
        """The same caller with the roles that count in `workspace_id`."""
        roles = self.roles | self.memberships.get(workspace_id, frozenset()) | granted
        return self if roles == self.roles else Principal(self.subject, roles)


ANONYMOUS = Principal("anonymous", frozenset(ROLES))
# who everyone is in read-only mode when auth is off
DEMO_VISITOR = Principal("demo-visitor", frozenset({"viewer"}))


class Authenticator(Protocol):
    def authenticate(self, request: Request) -> Principal | None:
        """Return who sent the request, or None if the credentials are missing or wrong."""
        ...


class AuthConfigError(ValueError):
    """Raised at startup when auth is switched on but not configured correctly."""


def _presented_key(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return request.headers.get("x-api-key", "").strip()


class ApiKeyAuthenticator:
    def __init__(self, keys: dict[str, Principal]) -> None:
        if not keys:
            raise AuthConfigError(
                "MA_PMO_AUTH_MODE=api_key needs at least one MA_PMO_API_KEYS entry"
            )
        self._keys = keys

    @classmethod
    def parse(cls, spec: str) -> ApiKeyAuthenticator:
        keys: dict[str, Principal] = {}
        for entry in (e.strip() for e in spec.split(",")):
            if not entry:
                continue
            parts = entry.split(":", 2)
            if len(parts) != 3:
                raise AuthConfigError("each MA_PMO_API_KEYS entry is name:role+role:key")
            name, roles_text, key = (p.strip() for p in parts)
            roles: set[str] = set()
            memberships: dict[str, set[str]] = {}
            for item in (r.strip() for r in roles_text.split("+") if r.strip()):
                where, _, role = item.rpartition("/")
                if where:
                    memberships.setdefault(where, set()).add(role)
                else:
                    roles.add(role)
            granted = roles.union(*memberships.values())
            if not name or not granted or granted - set(ROLES):
                raise AuthConfigError(f"API key '{name}': roles must be from {', '.join(ROLES)}"
                                      " (optionally as workspace/role)")
            if len(key) < MIN_KEY_LENGTH:
                raise AuthConfigError(
                    f"API key '{name}' is shorter than {MIN_KEY_LENGTH} characters"
                )
            if key in keys:
                raise AuthConfigError(f"API key for '{name}' is used twice")
            keys[key] = Principal(name, frozenset(roles),
                                  {w: frozenset(r) for w, r in memberships.items()})
        return cls(keys)

    def authenticate(self, request: Request) -> Principal | None:
        presented = _presented_key(request)
        if not presented:
            return None
        # compare against every key in constant time so timing does not reveal a prefix
        found = None
        for key, principal in self._keys.items():
            if hmac.compare_digest(presented.encode(), key.encode()):
                found = principal
        return found


def _load_custom(settings: Settings) -> Authenticator:
    target = settings.authenticator
    if ":" not in target:
        raise AuthConfigError("MA_PMO_AUTHENTICATOR must look like package.module:factory")
    module_name, attr = target.split(":", 1)
    module = importlib.import_module(module_name)
    factory: Callable[[Settings], Authenticator] = getattr(module, attr)
    return factory(settings)


def build_authenticator(settings: Settings) -> Authenticator | None:
    """None means auth is off."""
    mode = settings.auth_mode.strip().lower()
    if mode in ("", "off"):
        return None
    if mode == "api_key":
        return ApiKeyAuthenticator.parse(settings.api_keys)
    if mode == "oidc":
        from ma_pmo.api import oidc

        return oidc.from_settings(settings)
    if mode == "custom":
        return _load_custom(settings)
    raise AuthConfigError(
        f"unknown MA_PMO_AUTH_MODE '{settings.auth_mode}' (off | api_key | oidc | custom)"
    )


def required_role(method: str, path: str) -> str | None:
    """The role a request needs, or None for public endpoints."""
    if method == "OPTIONS" or path in PUBLIC_PATHS:
        return None
    if method in ("GET", "HEAD"):
        return "viewer"
    if path.startswith("/approvals/"):
        return "approver"
    if path.startswith("/integrations/") and path.endswith("/test"):
        return "admin"
    if path.startswith("/budgets"):
        return "admin"  # what the workspace may spend
    if path.startswith("/roles"):
        return "admin"  # who decides what (roadmap 9)
    if path.startswith(("/policy", "/tolerances", "/stop", "/retention")):
        return "admin"  # what the guardrails enforce, how far agents may go (roadmap 10)
    if path.startswith("/policy"):
        return "admin"  # what the guardrails enforce (roadmap 10)
    if path.startswith("/recommendations/") and path.endswith(("/approve", "/reject")):
        return "approver"  # deciding a model change, as publishing a workflow
    if path.startswith("/workflows/") and path.endswith("/publish"):
        return "approver"  # a draft is an operator's; putting it in use is an approver's
    return "operator"


def _roles_in(workspace_id: str, subject: str) -> frozenset[str] | None:
    from ma_pmo.db.workspaces import roles_in

    return roles_in(workspace_id, subject)


def _not_found(workspace_id: str) -> JSONResponse:
    return JSONResponse({"detail": tr(f"unknown workspace '{workspace_id}'",
                                      f"없는 워크스페이스입니다: '{workspace_id}'",
                                      f"未知的工作区“{workspace_id}”",
                                      f"ワークスペース「{workspace_id}」はありません")},
                        status_code=404)


class AuthMiddleware(BaseHTTPMiddleware):
    """Authenticates every request, picks its workspace, and enforces `required_role` with
    the roles the caller has there. Stores that Principal on `request.state.principal` for
    handlers (see `get_principal`) and runs the request in the workspace."""

    def __init__(self, app, authenticator: Authenticator | None = None,  # type: ignore[no-untyped-def]
                 read_only: bool = False) -> None:
        super().__init__(app)
        self.authenticator = authenticator
        self.read_only = read_only

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        role = required_role(request.method, request.url.path)
        if self.read_only and role not in (None, "viewer"):
            if request.url.path not in READ_ONLY_OPEN:
                return JSONResponse(
                    {"detail": tr("this is a read-only demo: install MA-PMO to change data or "
                                  "run agents",
                                  "읽기 전용 데모입니다: 데이터를 바꾸거나 에이전트를 실행하려면 "
                                  "MA-PMO를 설치해 주세요",
                                  "这是只读演示：如需修改数据或运行智能体，请安装 MA-PMO",
                                  "これは読み取り専用のデモです。データの変更やエージェント"
                                  "の実行にはMA-PMOをインストールしてください")},
                    status_code=403,
                )
            role = "viewer"
        found = self.authenticator.authenticate(request) if self.authenticator else ANONYMOUS
        if self.read_only and found is not None:
            found = DEMO_VISITOR if found is ANONYMOUS else Principal(
                found.subject, frozenset({"viewer"}) if found.roles else frozenset(),
                {w: frozenset({"viewer"}) for w, r in found.memberships.items() if r})
        if role is None:  # public: no credentials or workspace needed
            request.state.principal = found or Principal("anonymous")
            return await call_next(request)
        if found is None:
            return JSONResponse(
                {"detail": tr("authentication required: sign in or send an API key",
                              "인증이 필요합니다: 로그인하거나 API 키를 보내 주세요",
                              "需要身份验证：请登录或发送 API 密钥",
                              "認証が必要です。ログインするかAPIキーを送ってください")},
                status_code=401, headers={"WWW-Authenticate": "Bearer"},
            )
        if request.url.path in ACCOUNT_PATHS or request.url.path.startswith(ACCOUNT_PREFIX):
            request.state.principal = found
            return await call_next(request)
        name = request.headers.get(workspace.HEADER) or workspace.current()
        granted = await run_in_threadpool(_roles_in, name, found.subject)
        principal = found.in_workspace(name, frozenset({"viewer"}) if self.read_only and granted
                                       else granted or frozenset())
        if granted is None or not principal.roles:  # a stranger cannot tell it exists
            return _not_found(name)
        if not principal.has(role):
            return JSONResponse(
                {"detail": tr(f"'{principal.subject}' needs the '{role}' role",
                              f"'{principal.subject}'에게 '{role}' 역할이 필요합니다",
                              f"“{principal.subject}”需要“{role}”角色",
                              f"「{principal.subject}」には「{role}」ロールが必要です")},
                status_code=403,
            )
        request.state.principal = principal
        with workspace.use(name):
            return await call_next(request)


def get_principal(request: Request) -> Principal:
    """FastAPI dependency: the authenticated user (ANONYMOUS when auth is off)."""
    return getattr(request.state, "principal", ANONYMOUS)


# handler parameter type: `def view(principal: CurrentPrincipal)`
CurrentPrincipal = Annotated[Principal, Depends(get_principal)]

