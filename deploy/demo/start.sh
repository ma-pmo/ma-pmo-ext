#!/bin/bash
# Public demo: seed the demo portfolio, start the API on localhost only, then the dashboard
# on $PORT. The dashboard passes /api/* to the API (app/api/[...path]/route.ts). If either
# process stops, the container stops, so the host restarts it with fresh demo data.
set -e
python -m ma_pmo.db.init
uvicorn ma_pmo.api.main:app --host 127.0.0.1 --port 8000 &
node web/server.js &
wait -n
exit 1
