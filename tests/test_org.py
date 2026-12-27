# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""The organisation's admin view (roadmap 18 step 2): who may see and change what."""
from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ma_pmo.api.auth import ApiKeyAuthenticator, AuthMiddleware
from ma_pmo.api.main import language
from ma_pmo.api.routers import org
from ma_pmo.core import workspace
from ma_pmo.db import workspaces
from ma_pmo.db.models import DecisionRecord
from ma_pmo.db.session import get_session

ROOT = "root-key-0123456789abcd"
LEAD = "lead-key-0123456789abcd"
VIC = "vic-key-0123456789abcdef"
WS = f"org-{uuid.uuid4().hex[:6]}"
KEYS = f"root:admin:{ROOT},lead:{WS}/admin:{LEAD},vic:viewer:{VIC}"


def _client() -> TestClient:
    app = FastAPI()
    app.add_middleware(AuthMiddleware, authenticator=ApiKeyAuthenticator.parse(KEYS))
    app.middleware("http")(language)
    app.include_router(org.router)
    return TestClient(app)


def _h(key: str) -> dict[str, str]:
    return {"X-API-Key": key}


def test_only_an_organisation_admin_sees_every_workspace_and_creates_one(monkeypatch):
    from ma_pmo.core.config import Settings

    monkeypatch.setattr(org, "get_settings",
                        lambda: Settings(MA_PMO_AUTH_MODE="api_key", MA_PMO_API_KEYS=KEYS))
    c = _client()
    assert c.get("/org/workspaces", headers=_h(VIC)).status_code == 403
    assert c.get("/org/workspaces", headers=_h(LEAD)).status_code == 403
    assert c.post("/org/workspaces", json={"id": WS}, headers=_h(LEAD)).status_code == 403
    r = c.post("/org/workspaces", json={"id": WS, "name": "Org test"}, headers=_h(ROOT))
    assert r.status_code == 201 and r.json()["name"] == "Org test"
    assert c.post("/org/workspaces", json={"id": WS}, headers=_h(ROOT)).status_code == 422
    assert c.post("/org/workspaces", json={"id": "has space"},
                  headers=_h(ROOT)).status_code == 422
    rows = {w["id"]: w for w in c.get("/org/workspaces", headers=_h(ROOT)).json()}
    assert {"budget", "policy", "stopped", "members"} <= set(rows[WS])
    access = c.get("/org", headers=_h(ROOT)).json()
    assert access["mode"] == "api_key"
    assert {"name": "lead", "roles": [], "workspaces": {WS: ["admin"]}} in access["api_keys"]
    assert all("key" not in k for k in access["api_keys"])  # names and roles, never keys


def test_a_workspace_admin_manages_members_there_and_nowhere_else():
    c = _client()
    if not workspaces.exists(WS):
        workspaces.create(WS)
    r = c.post(f"/org/workspaces/{WS}/members", json={"principal": "ana@example.test",
                                                      "role": "approver"}, headers=_h(LEAD))
    assert r.status_code == 200 and r.json()["added"] is True
    assert {"principal": "ana@example.test", "roles": ["approver"]} in r.json()["members"]
    again = c.post(f"/org/workspaces/{WS}/members", json={"principal": "ana@example.test",
                                                          "role": "approver"}, headers=_h(LEAD))
    assert again.json()["added"] is False
    assert c.post(f"/org/workspaces/{WS}/members", json={"principal": "x", "role": "root"},
                  headers=_h(LEAD)).status_code == 422
    # the viewer sees the workspace but may not change it; another workspace is not found
    assert c.get(f"/org/workspaces/{WS}/members", headers=_h(VIC)).status_code == 403
    assert c.get("/org/workspaces/default/members", headers=_h(LEAD)).status_code == 404
    gone = c.delete(f"/org/workspaces/{WS}/members",
                    params={"member": "ana@example.test", "role": "approver"}, headers=_h(LEAD))
    assert gone.json()["removed"] is True and gone.json()["members"] == []


def test_changes_are_in_the_decision_log_and_a_lead_cannot_remove_their_own_admin():
    c = _client()
    if not workspaces.exists(WS):
        workspaces.create(WS)
    workspaces.grant(WS, "lead", "admin")
    r = c.delete(f"/org/workspaces/{WS}/members", params={"member": "lead", "role": "admin"},
                 headers=_h(LEAD))
    assert r.status_code == 409
    c.post(f"/org/workspaces/{WS}/members", json={"principal": "bo", "role": "viewer"},
           headers=_h(ROOT))
    with workspace.use(WS), get_session() as s:
        titles = [d.title for d in s.query(DecisionRecord).filter(
            DecisionRecord.kind == "membership")]
    assert "viewer granted to bo" in titles
