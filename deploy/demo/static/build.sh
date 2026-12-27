#!/bin/sh
# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
# Builds the static demo (a Hugging Face static Space: no server, free) into OUT:
# the dashboard's static export, runtime-config.js, the Space card, and snapshot.json recorded
# from the read-only demo container. Needs Docker, Google Chrome and apps/web's node_modules.
#   deploy/demo/static/build.sh [OUT]          (default deploy/demo/static/out)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../.." && pwd)
OUT=${1:-$HERE/out}
PORT=${PORT:-17861}

docker build -q -f "$ROOT/deploy/demo/Dockerfile" --build-context source="$ROOT" -t ma-pmo/demo:static "$ROOT" >/dev/null
cid=$(docker run -d --rm -p "$PORT:7860" ma-pmo/demo:static)
trap 'docker stop "$cid" >/dev/null' EXIT
i=0
until curl -sf "http://localhost:$PORT/api/health" >/dev/null; do
  i=$((i + 1)); [ "$i" -gt 90 ] && { echo "demo did not start" >&2; exit 1; }; sleep 2
done

rm -rf "$OUT" && mkdir -p "$OUT"
docker cp "$cid:/app/web/." "$OUT/"
cp "$HERE/runtime-config.js" "$OUT/runtime-config.js"
cp "$HERE/space-README.md" "$OUT/README.md"
node "$HERE/record.mjs" --base "http://localhost:$PORT" --out "$OUT/snapshot.json"
echo "static demo in $OUT"
