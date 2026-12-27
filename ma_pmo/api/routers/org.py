# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The organisation's admin view (roadmap 18 step 2): every workspace in one place.

GET    /org                                         : how people get roles (auth mode, the
                                                      OIDC group map, API key names; no secrets)
GET    /org/usage?months=6[&format=csv]             : runs, LLM calls, tokens, cost per
                                                      workspace and month
GET    /org/workspaces                              : each workspace with its members, budget,
                                                      policy version and stop switch
POST   /org/workspaces                              : create one {id, name}
GET    /org/workspaces/{id}/members                 : its stored memberships
POST   /org/workspaces/{id}/members                 : grant {principal, role}
DELETE /org/workspaces/{id}/members?member=&role=

These paths pick no workspace (like GET /workspaces). Listing every workspace and creating one
needs `admin` everywhere (an organisation admin). Members of one workspace can also be managed
by someone who is `admin` in that workspace. Every change is in the decision log.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ma_pmo.api.auth import ANONYMOUS, CurrentPrincipal, Principal
from ma_pmo.core import workspace
from ma_pmo.core.config import get_settings
from ma_pmo.core.i18n import tr
from ma_pmo.core.workspace import ROLES
from ma_pmo.db import workspaces

router = APIRouter(tags=["organisation"])


def _org_admin(principal: Principal) -> None:
    if "admin" not in principal.roles:
        raise HTTPException(status_code=403, detail=tr(
            f"'{principal.subject}' needs the 'admin' role in every workspace",
            f"'{principal.subject}'에게 모든 워크스페이스의 'admin' 역할이 필요합니다",
            f"“{principal.subject}”需要在所有工作区拥有“admin”角色",
            f"「{principal.subject}」にはすべてのワークスペースの「admin」ロールが必要です"))


def _can_manage(principal: Principal, workspace_id: str) -> None:
    """An organisation admin, or an admin of this workspace. Strangers get the same 404 as
    for a workspace that does not exist."""
    granted = workspaces.roles_in(workspace_id, principal.subject)
    roles = principal.in_workspace(workspace_id, granted or frozenset()).roles
    if granted is None or not roles:
        raise HTTPException(status_code=404, detail=tr(
            f"unknown workspace '{workspace_id}'", f"없는 워크스페이스입니다: '{workspace_id}'",
            f"未知的工作区“{workspace_id}”", f"ワークスペース「{workspace_id}」はありません"))
    if "admin" not in roles:
        raise HTTPException(status_code=403, detail=tr(
            f"'{principal.subject}' needs the 'admin' role in '{workspace_id}'",
            f"'{principal.subject}'에게 '{workspace_id}'의 'admin' 역할이 필요합니다",
            f"“{principal.subject}”需要“{workspace_id}”中的“admin”角色",
            f"「{principal.subject}」には「{workspace_id}」の「admin」ロールが必要です"))


def _by(principal: Principal) -> str:
    return principal.subject if principal is not ANONYMOUS else "anonymous"


def _record(workspace_id: str, what: str, by: str, detail: dict[str, Any]) -> None:
    """In the workspace's decision log: a later grant or revoke of the same role supersedes."""
    from ma_pmo.core import decisions

    subject = (f"{workspace_id}:{detail['principal']}:{detail['role']}" if "principal" in detail
               else f"{workspace_id}:workspace")
    with workspace.use(workspace_id):
        decisions.record("membership", subject, what, "committed",
                         context=what, outcome={"chosen": detail["action"], **detail},
                         decision_makers=[{"who": by, "role": "admin"}])


@router.get("/org")
def access(principal: CurrentPrincipal) -> dict:
    """Where roles come from, so an admin can see why someone can or cannot do something."""
    _org_admin(principal)
    s = get_settings()
    mode = s.auth_mode.strip().lower() or "off"
    out: dict[str, Any] = {"mode": mode, "read_only": s.read_only, "roles": list(ROLES)}
    if mode == "oidc":
        from ma_pmo.api.oidc import parse_role_map

        out["oidc"] = {
            "issuer": s.oidc_issuer, "client_id": s.oidc_audience,
            "groups_claim": s.oidc_groups_claim, "subject_claim": s.oidc_subject_claim,
            "groups": [{"group": g, "roles": sorted(r), "workspaces": {w: sorted(x)
                                                                       for w, x in ws.items()}}
                       for g, (r, ws) in sorted(parse_role_map(s.oidc_role_map).items())]}
    if mode == "api_key":
        from ma_pmo.api.auth import ApiKeyAuthenticator

        keys = ApiKeyAuthenticator.parse(s.api_keys)._keys.values()
        out["api_keys"] = [{"name": p.subject, "roles": sorted(p.roles),
                            "workspaces": {w: sorted(r) for w, r in p.memberships.items()}}
                           for p in sorted(keys, key=lambda p: p.subject)]
    return out


def _summary(workspace_id: str, name: str) -> dict:
    from ma_pmo.core import budgets, policy, retention, safety

    with workspace.use(workspace_id):
        budget = budgets.status()
        current = policy.current()
        stop = safety.stop()
        keep = retention.periods()
    members = workspaces.members(workspace_id)
    return {"id": workspace_id, "name": name,
            "members": len({m["principal"] for m in members}),
            "admins": sorted({m["principal"] for m in members if m["role"] == "admin"}),
            "budget": {"spent_usd": budget["month"]["spent_usd"],
                       "warn_usd": budget["month"]["warn_usd"],
                       "limit_usd": budget["month"]["limit_usd"]},
            "policy": {"version": current["version"], "created_by": current["created_by"],
                       "created_at": current["created_at"]},
            "stopped": bool(stop.get("all")), "retention": keep}


@router.get("/org/usage")
def usage(principal: CurrentPrincipal, months: int = 6, format: str = "json") -> Any:
    """Runs, LLM calls, tokens and cost per workspace and month (`format=csv` for a sheet)."""
    from fastapi.responses import PlainTextResponse

    from ma_pmo.core import usage as ledger

    _org_admin(principal)
    data = ledger.report(months)
    if format == "csv":
        return PlainTextResponse(ledger.to_csv(data), media_type="text/csv", headers={
            "content-disposition": f'attachment; filename="ma-pmo-usage-{data["months"][0]}-'
                                   f'{data["months"][-1]}.csv"'})
    return data


@router.get("/org/workspaces")
def all_workspaces(principal: CurrentPrincipal) -> list[dict]:
    _org_admin(principal)
    return [_summary(w["id"], w["name"]) for w in workspaces.list_all()]


class NewWorkspace(BaseModel):
    id: str
    name: str = ""


@router.post("/org/workspaces", status_code=201)
def create_workspace(body: NewWorkspace, principal: CurrentPrincipal) -> dict:
    _org_admin(principal)
    try:
        workspaces.create(body.id.strip(), body.name.strip())
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    _record(body.id.strip(), f"workspace created: {body.id.strip()}", _by(principal),
            {"action": "create", "name": body.name.strip() or body.id.strip()})
    return _summary(body.id.strip(), body.name.strip() or body.id.strip())


@router.get("/org/workspaces/{workspace_id}/members")
def list_members(workspace_id: str, principal: CurrentPrincipal) -> dict:
    _can_manage(principal, workspace_id)
    grouped: dict[str, list[str]] = {}
    for m in workspaces.members(workspace_id):
        grouped.setdefault(m["principal"], []).append(m["role"])
    return {"workspace": workspace_id,
            "members": [{"principal": p, "roles": sorted(r)} for p, r in sorted(grouped.items())]}


class Grant(BaseModel):
    principal: str
    role: str


@router.post("/org/workspaces/{workspace_id}/members")
def grant(workspace_id: str, body: Grant, principal: CurrentPrincipal) -> dict:
    _can_manage(principal, workspace_id)
    who = body.principal.strip()
    if not who:
        raise HTTPException(status_code=422, detail=tr("say who gets the role",
                                                       "역할을 받을 사람을 적어 주세요",
                                                       "请填写由谁获得该角色",
                                                       "ロールを付与する相手を入力してくださ"
                                                       "い"))
    try:
        added = workspaces.grant(workspace_id, who, body.role)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    if added:
        _record(workspace_id, f"{body.role} granted to {who}", _by(principal),
                {"action": "grant", "principal": who, "role": body.role})
    return {"added": added, **list_members(workspace_id, principal)}


@router.delete("/org/workspaces/{workspace_id}/members")
def revoke(workspace_id: str, member: str, role: str, principal: CurrentPrincipal) -> dict:
    """`?member=ana@example.com&role=approver` (a name may hold any character)."""
    _can_manage(principal, workspace_id)
    if member == principal.subject and role == "admin" and "admin" not in principal.roles:
        raise HTTPException(status_code=409, detail=tr(
            "you would lose admin here: ask another admin to do it",
            "여기서 관리자 권한을 잃게 됩니다: 다른 관리자에게 부탁하세요",
            "这样您会失去此处的管理员权限：请让其他管理员操作",
            "ご自身の管理者権限がなくなります。ほかの管理者に依頼してください"))
    removed = workspaces.revoke(workspace_id, member, role)
    if removed:
        _record(workspace_id, f"{role} revoked from {member}", _by(principal),
                {"action": "revoke", "principal": member, "role": role})
    return {"removed": removed, **list_members(workspace_id, principal)}
