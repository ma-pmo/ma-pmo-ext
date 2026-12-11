.PHONY: dev db-init api web test test-smoke test-regression lint fmt clean infra-up infra-down

# `make dev` installs into .venv with uv when uv is present; run the tools from there too
# (with the same extras, so `uv run` does not drop them)
EXTRAS := --extra dev --extra mcp --extra otel
RUN := $(shell command -v uv >/dev/null 2>&1 && echo "uv run $(EXTRAS)")

# install dependencies (uv if available, otherwise pip)
dev:
	@if command -v uv >/dev/null 2>&1; then uv sync $(EXTRAS); \
	else python -m pip install -e ".[dev,mcp,otel]"; fi
	@test -f .env || cp .env.example .env
	@echo "✓ Done. Next: make db-init, then make api (and make web for the dashboard)."
	@echo "  No API key is needed: every agent runs offline. Optional: ANTHROPIC_API_KEY in .env, or make api-ollama."

# create SQLite schema + load fixtures
db-init:
	$(RUN) python -m ma_pmo.db.init

# experiment harness — full scenario sweep report
harness:
	$(RUN) python -m ma_pmo.harness.cli full_suite --save

# start FastAPI (uses .env)
api:
	$(RUN) uvicorn ma_pmo.api.main:app --reload --host 0.0.0.0 --port 8000

# start with local Ollama for the real LLM path (free, no API key)
api-ollama:
	LLM_MODEL=ollama_chat/llama3.1:8b LLM_MODEL_FAST=ollama_chat/llama3.1:8b \
	LLM_API_BASE=http://localhost:11434 \
	$(RUN) uvicorn ma_pmo.api.main:app --reload --host 0.0.0.0 --port 8000

# check Ollama status and models
ollama-check:
	@curl -s http://localhost:11434/api/tags | python3 -c "import sys,json;print('installed models:',[m['name'] for m in json.load(sys.stdin).get('models',[])])" || echo "Ollama is not running (ollama serve)"

# Next.js dashboard
web:
	cd apps/web && npm install && npm run dev

test:
	$(RUN) pytest -q

# fast checks: app boots, main endpoints answer, pipeline runs with integrations
test-smoke:
	$(RUN) pytest -q -m smoke

# pinned results on the demo portfolio (gate decisions, routing, payload shapes, ...)
test-regression:
	$(RUN) pytest -q -m regression

lint:
	$(RUN) ruff check .
	$(RUN) mypy ma_pmo

fmt:
	$(RUN) ruff format .
	$(RUN) ruff check --fix .

# production infra (Postgres/Redis/Langfuse) — switch on later
infra-up:
	docker compose -f infra/docker-compose.yml up -d

infra-down:
	docker compose -f infra/docker-compose.yml down

clean:
	rm -f ma_pmo.db ma_pmo_checkpoints.sqlite
	find . -type d -name __pycache__ -exec rm -rf {} +
