#!/bin/sh
# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
# migrate the schema + load fixtures/lessons (idempotent), then start the API.
# A failed migration must stop the container: the API would run on the wrong schema.
set -e
python -m ma_pmo.db.init
exec uvicorn ma_pmo.api.main:app --host 0.0.0.0 --port 8000
