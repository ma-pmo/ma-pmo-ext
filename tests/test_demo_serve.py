"""The public demo server (deploy/demo/serve.py): static dashboard and the API on one port."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SERVE = Path(__file__).resolve().parents[1] / "deploy" / "demo" / "serve.py"


@pytest.fixture
def client(tmp_path, monkeypatch):  # type: ignore[no-untyped-def]
    (tmp_path / "index.html").write_text("<h1>overview</h1>")
    (tmp_path / "projects").mkdir()
    (tmp_path / "projects" / "index.html").write_text("<h1>projects</h1>")
    monkeypatch.setenv("MA_PMO_WEB_DIR", str(tmp_path))
    spec = importlib.util.spec_from_file_location("demo_serve", SERVE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return TestClient(module.app)


def test_pages_come_from_the_static_export(client):  # type: ignore[no-untyped-def]
    assert "overview" in client.get("/").text
    assert "projects" in client.get("/projects/").text


def test_api_is_under_the_prefix_with_its_own_paths(client):  # type: ignore[no-untyped-def]
    assert client.get("/api/health").json() == {"status": "ok"}
    # the API sees /projects, not /api/projects, so it does not clash with the page
    assert client.get("/api/projects").headers["content-type"].startswith("application/json")


def test_dashboard_is_told_to_call_the_prefix(client):  # type: ignore[no-untyped-def]
    r = client.get("/runtime-config.js")
    assert '"apiBase": "/api"' in r.text and r.headers["cache-control"] == "no-store"


def test_no_next_server_routes(client):  # type: ignore[no-untyped-def]
    assert client.get("/_next/image?url=%2Flogo.png&w=64&q=75").status_code == 404
