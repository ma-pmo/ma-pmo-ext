# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Public demo server: the dashboard's static files and the API on one port, with no Node.

The dashboard is a static export (`MA_PMO_STATIC_EXPORT=1 next build`), so no Next.js server
faces the internet. `/api/*` goes to the MA-PMO API with the prefix taken off, so every path
the API sees, and checks roles on, is the same as when it runs alone. `/runtime-config.js`
tells the dashboard to call `/api`.

    MA_PMO_WEB_DIR=web uvicorn serve:app --port 7860
"""
from __future__ import annotations

import os
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, Response
from starlette.staticfiles import StaticFiles

from ma_pmo.api.main import app as api

PREFIX = "/api"
RUNTIME_CONFIG = b'window.__MA_PMO__ = {"apiBase": "/api"};\n'

WEB_DIR = Path(os.environ.get("MA_PMO_WEB_DIR", "web"))
web = StaticFiles(directory=WEB_DIR, html=True)


def _not_found() -> Response:
    page = WEB_DIR / "404.html"
    if page.is_file():
        return FileResponse(page, status_code=404)
    return Response("Not found", status_code=404)


async def app(scope, receive, send):  # type: ignore[no-untyped-def]
    if scope["type"] == "lifespan":
        await api(scope, receive, send)
        return
    path = scope["path"]
    if path == PREFIX or path.startswith(PREFIX + "/"):
        inner = path[len(PREFIX):] or "/"
        scope = {**scope, "path": inner, "raw_path": inner.encode()}
        await api(scope, receive, send)
    elif path == "/runtime-config.js":
        await Response(RUNTIME_CONFIG, media_type="application/javascript",
                       headers={"Cache-Control": "no-store"})(scope, receive, send)
    else:
        try:
            await web(scope, receive, send)
        except HTTPException as e:  # no such file; StaticFiles leaves the page to the app
            response = _not_found() if e.status_code == 404 else Response(status_code=e.status_code)
            await response(scope, receive, send)
