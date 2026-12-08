#!/bin/sh
# Public demo: seed the demo portfolio, then serve the dashboard's static files and the API
# on $PORT (serve.py). Every start brings the demo data back to where it began.
set -e
python -m ma_pmo.db.init
# behind the host's HTTPS proxy: keep https in redirects such as /projects -> /projects/
exec uvicorn serve:app --host 0.0.0.0 --port "${PORT:-7860}" --proxy-headers --forwarded-allow-ips "*"
