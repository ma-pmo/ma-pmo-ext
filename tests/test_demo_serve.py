# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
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


def test_the_demo_seed_fills_the_pages(tmp_path):
    """start.sh runs db.init then seed.py: without seed.py every heatmap cell was 0%, and no
    risk had a chance of slipping to show. Today shows two decisions the agents disagree on."""
    import os
    import subprocess
    import sys

    docs = SERVE.parents[2] / "docs"  # the Dockerfile puts capture_seed.py next to seed.py
    env = {**os.environ, "PYTHONPATH": f"{docs}{os.pathsep}{os.environ.get('PYTHONPATH', '')}",
           "MA_PMO_REPORT_AS_OF": "2026-02-16", "DB_URL": f"sqlite:///{tmp_path / 'demo.db'}",
           "CHECKPOINT_DB": str(tmp_path / "ck.sqlite"), "ANTHROPIC_API_KEY": "", "LLM_MODEL": ""}
    seed = SERVE.parent / "seed.py"
    check = ("from ma_pmo.core import resources;"
             "d = resources.load('PORTFOLIO#2026-Q1');"
             "pct = {r['id']: max(c['pct'] for c in r['cells']) for r in d['resources']};"
             "print(pct['R-01'] > 0, pct['R-03'] > 100);"
             "from ma_pmo.core import overview;"
             "a = [r['assessment'] for r in overview._open_risks('PORTFOLIO#2026-Q1').values()];"
             "print(bool(a) and all(x['interval'] and x['reasons'] for x in a));"
             "from ma_pmo.core import cases;"
             "print([c['project_id'] for c in cases.build('PORTFOLIO#2026-Q1')['cases']])")
    for args in (["-m", "ma_pmo.db.init"], [str(seed)], ["-c", check]):
        out = subprocess.run([sys.executable, *args], env=env, cwd=tmp_path, check=True,
                             capture_output=True, text=True).stdout
    assert out.strip().splitlines()[-3:] == ["True True", "True", "['PROJ-31', 'PROJ-14']"]
