# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Read-only mode (`MA_PMO_READ_ONLY`), for a public demo: everyone reads, nobody writes.

Built like test_auth.py: the shared `app` keeps read-only off, so the checks run on a second
app made from the same routers with the middleware switched to read-only.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ma_pmo.api.auth import ApiKeyAuthenticator, AuthMiddleware
from ma_pmo.api.main import app as default_app
from ma_pmo.api.main import language, system_status, whoami
from ma_pmo.api.routers import approvals, policy, scenarios, workflows
from ma_pmo.core.config import Settings, get_settings

ADMIN = "admin-key-0123456789abc"


def _demo_app(authenticator=None) -> TestClient:  # type: ignore[no-untyped-def]
    app = FastAPI()
    app.add_middleware(AuthMiddleware, authenticator=authenticator, read_only=True)
    app.middleware("http")(language)
    for router in (approvals.router, policy.router, scenarios.router, workflows.router):
        app.include_router(router)
    app.get("/health")(lambda: {"status": "ok"})
    app.get("/auth/whoami")(whoami)
    return TestClient(app)


@pytest.mark.smoke
def test_reads_work_and_writes_are_refused():
    client = _demo_app()
    assert client.get("/health").status_code == 200
    assert client.get("/approvals").status_code == 200
    assert client.get("/scenarios").status_code == 200
    assert client.get("/stop").status_code == 200
    for method, path in [("post", "/scenarios/weekly-status/run"), ("put", "/stop"),
                         ("put", "/policy"), ("post", "/approvals/1"),
                         ("post", "/workflows/x/versions"), ("delete", "/roles/1")]:
        r = client.request(method.upper(), path, json={})
        assert r.status_code == 403, (method, path, r.text)
        assert "read-only demo" in r.json()["detail"]


def test_refusal_follows_the_language():
    r = _demo_app().put("/stop?lang=ko", json={"all": True})
    assert r.status_code == 403 and "읽기 전용 데모" in r.json()["detail"]


def test_checks_that_store_nothing_stay_open():
    r = _demo_app().post("/workflows/validate", json={"id": "x", "steps": []})
    assert r.status_code != 403


def test_everyone_is_a_viewer():
    me = _demo_app().get("/auth/whoami").json()
    assert me["roles"] == ["viewer"] and me["auth_enabled"] is True


def test_even_an_admin_key_cannot_write():
    client = _demo_app(ApiKeyAuthenticator.parse(f"root:admin:{ADMIN}"))
    headers = {"X-API-Key": ADMIN}
    assert client.get("/approvals", headers=headers).status_code == 200
    assert client.put("/stop", json={"all": True}, headers=headers).status_code == 403
    assert client.get("/auth/whoami", headers=headers).json()["roles"] == ["viewer"]
    assert client.get("/approvals").status_code == 401  # api_key mode still needs a key


def test_off_by_default():
    client = TestClient(default_app)
    assert client.get("/system").json()["read_only"] is False
    assert client.get("/auth/whoami").json()["read_only"] is False
    assert get_settings().read_only is False and system_status()["read_only"] is False


def test_switched_on_by_the_environment(monkeypatch):
    monkeypatch.setenv("MA_PMO_READ_ONLY", "true")
    assert Settings().read_only is True
