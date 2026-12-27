# MA-PMO public demo: the API and the dashboard in one container, read-only, no LLM, no key.
# The dashboard is a static export served by Python, so no Next.js server is exposed.
# Runs on any host that runs one container (one port, 7860, user 1000, as a Hugging Face Docker
# Space expects); the public static Space is recorded from it (deploy/demo/static). The sources come from GitHub at MA_PMO_REF, so this file is all a Space
# needs. To build from a local checkout instead:
#   docker build -f deploy/demo/Dockerfile --build-context source=. -t ma-pmo/demo .
# Every start seeds the demo portfolio again (SQLite inside the container), so the demo is back
# to where it began after each restart. See deploy/demo/README.md.

# --- sources: a tag or branch of the repository (replaced by --build-context source=...) ---
FROM alpine/git:2.47.2 AS clone
ARG MA_PMO_REF=main
RUN git clone --depth 1 --branch "$MA_PMO_REF" https://github.com/ma-pmo/ma-pmo-ext.git /src

FROM scratch AS source
COPY --from=clone /src /

# --- dashboard: a static export, so no Next.js server runs in the demo ---
FROM node:20-slim AS web
WORKDIR /web
ENV NEXT_TELEMETRY_DISABLED=1 MA_PMO_STATIC_EXPORT=1 NEXT_PUBLIC_API_BASE=/api
COPY --from=source /apps/web/package.json /apps/web/package-lock.json ./
RUN npm ci
COPY --from=source /apps/web ./
# runtime-config.js is a server route; in the demo serve.py answers it
RUN rm -rf node_modules/.cache .next out app/runtime-config.js && npm run build

# --- API + static dashboard on one port ---
FROM python:3.11-slim
RUN useradd -m -u 1000 user
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app PIP_NO_CACHE_DIR=1 \
    DB_URL=sqlite:////app/data/ma_pmo.db CHECKPOINT_DB=/app/data/ma_pmo_checkpoints.sqlite \
    MA_PMO_READ_ONLY=true MA_PMO_WEB_DIR=/app/web PORT=7860 \
    MA_PMO_REPORT_AS_OF=2026-02-16
COPY --from=source /pyproject.toml /README.md /README.ko.md ./
COPY --from=source /ma_pmo ./ma_pmo
RUN pip install --no-cache-dir . && rm -rf /root/.cache
COPY --from=web /web/out ./web
COPY --from=source /deploy/demo/serve.py /deploy/demo/seed.py /deploy/demo/start.sh \
    /docs/capture_seed.py ./
RUN chmod +x start.sh && mkdir -p /app/data && chown -R user /app/data
USER user
EXPOSE 7860
CMD ["./start.sh"]
