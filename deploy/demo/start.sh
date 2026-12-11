#!/bin/sh
# Public demo: seed the demo portfolio (db.init, then seed.py), then serve the dashboard's static files and the API
# on $PORT (serve.py). Every start brings the demo data back to where it began.
set -e
python -m ma_pmo.db.init
python seed.py  # A3's allocations and another portfolio's booking, for /resources
# behind the host's HTTPS proxy: keep https in redirects such as /projects -> /projects/
exec uvicorn serve:app --host 0.0.0.0 --port "${PORT:-7860}" --proxy-headers --forwarded-allow-ips "*"
