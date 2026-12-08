# MA-PMO public demo: the API and the dashboard in one container, read-only, no LLM, no key.
# Made for a Hugging Face Docker Space (one port, 7860, user 1000) and works on any host that
# runs one container. The sources come from GitHub at MA_PMO_REF, so this file is all a Space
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

# --- dashboard (Next.js standalone) ---
FROM node:20-slim AS web
WORKDIR /web
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=source /apps/web/package.json /apps/web/package-lock.json ./
RUN npm ci
COPY --from=source /apps/web ./
RUN rm -rf node_modules/.cache .next && npm run build

# --- API + dashboard ---
FROM python:3.11-slim
COPY --from=node:20-slim /usr/local/bin/node /usr/local/bin/node
RUN useradd -m -u 1000 user
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app PIP_NO_CACHE_DIR=1 \
    DB_URL=sqlite:////app/data/ma_pmo.db CHECKPOINT_DB=/app/data/ma_pmo_checkpoints.sqlite \
    MA_PMO_READ_ONLY=true \
    MA_PMO_API_PROXY=http://127.0.0.1:8000 MA_PMO_API_BASE=/api \
    NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=7860
COPY --from=source /pyproject.toml /README.md /README.ko.md ./
COPY --from=source /ma_pmo ./ma_pmo
RUN pip install --no-cache-dir . && rm -rf /root/.cache
COPY --from=web --chown=user /web/.next/standalone ./web
COPY --from=web --chown=user /web/.next/static ./web/.next/static
COPY --from=web --chown=user /web/public ./web/public
COPY --from=source --chown=user /deploy/demo/start.sh ./start.sh
RUN chmod +x start.sh && mkdir -p /app/data && chown -R user /app/data
USER user
EXPOSE 7860
CMD ["./start.sh"]
