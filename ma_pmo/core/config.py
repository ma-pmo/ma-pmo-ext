# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Global settings — loaded from .env via pydantic-settings.

Paper §5 tech stack: the LLM gateway abstracts providers (LiteLLM); state is
lightweight first (SQLite).
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # LLM gateway (provider abstraction — Anthropic/Ollama/others)
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    llm_model: str = Field(default="anthropic/claude-sonnet-5", alias="LLM_MODEL")
    llm_model_fast: str = Field(
        default="anthropic/claude-haiku-4-5-20251001", alias="LLM_MODEL_FAST"
    )
    # local/private endpoint (e.g. Ollama http://localhost:11434); empty = provider default
    llm_api_base: str = Field(default="", alias="LLM_API_BASE")
    llm_temperature: float = Field(default=0.2, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=4096, alias="LLM_MAX_TOKENS")
    # mark the system prompt cacheable where the provider supports it (Anthropic)
    llm_prompt_cache: bool = Field(default=True, alias="LLM_PROMPT_CACHE")
    # your own prices (JSON, see core/costs.py); empty = the table bundled with LiteLLM
    price_table: str = Field(default="", alias="MA_PMO_PRICE_TABLE")

    # data / state
    db_url: str = Field(default="sqlite:///./ma_pmo.db", alias="DB_URL")
    checkpoint_db: str = Field(
        default="./ma_pmo_checkpoints.sqlite", alias="CHECKPOINT_DB"
    )

    # HITL / governance
    # reviewed runs: A8 also offers alternatives for the decisions it challenges. Off by default:
    # the evaluation found no change in what commits (docs/REVIEW-EVAL.md)
    review_alternatives: bool = Field(default=False, alias="MA_PMO_REVIEW_ALTERNATIVES")
    # days a commitment has when nobody gave it a due date (a gate's conditions, say)
    commitment_due_days: int = Field(default=14, alias="MA_PMO_COMMITMENT_DUE_DAYS", ge=1)
    # days a person has to answer an agent's question before its default is used
    question_due_days: int = Field(default=3, alias="MA_PMO_QUESTION_DUE_DAYS", ge=0)
    # days between the steps of a violated commitment's escalation chain
    commitment_escalate_days: int = Field(default=2, alias="MA_PMO_COMMITMENT_ESCALATE_DAYS",
                                          ge=0)
    hitl_confidence_threshold: float = Field(
        default=0.6, alias="HITL_CONFIDENCE_THRESHOLD"
    )
    # a step that fails with a transient error runs again this many more times, waiting this
    # long first, doubled each time (core/recovery.py)
    step_retries: int = Field(default=2, alias="MA_PMO_STEP_RETRIES", ge=0)
    step_retry_wait_s: float = Field(default=0.5, alias="MA_PMO_STEP_RETRY_WAIT_S", ge=0)
    # A4's alerts: instead of the fixed threshold, one that keeps the share of wrong alerts
    # committed without a person at most this, with probability 1 - delta (core/risk_control.py)
    hitl_risk_alpha: float | None = Field(default=None, alias="HITL_RISK_ALPHA")
    # A4's learned slip scorer (docs/PREDICT-EVAL.md), off by default; its alerts always go to
    # a person
    a4_model: str = Field(default="", alias="MA_PMO_A4_MODEL")
    # sprint delivery model (roadmap 13 step 3, docs/SPRINT-EVAL.md): `ma-pmo benchmark fit-sprint`
    sprint_model: str = Field(default="", alias="MA_PMO_SPRINT_MODEL")
    hitl_risk_delta: float = Field(default=0.1, alias="HITL_RISK_DELTA")
    # a fast-tier A4 rating two or more levels from the rule baseline is asked again of the
    # standard model (agents/risk.py)
    a4_defer: bool = Field(default=True, alias="MA_PMO_A4_DEFER")
    # reports: a project is outside tolerance when its SPI is below this, or its projected
    # finish is more than this many days after its deadline
    tolerance_spi: float = Field(default=0.9, alias="MA_PMO_TOLERANCE_SPI")
    tolerance_slip_days: int = Field(default=0, alias="MA_PMO_TOLERANCE_SLIP_DAYS")
    # reports are as of this date (YYYY-MM-DD) instead of today, e.g. to reproduce a past report
    report_as_of: str | None = Field(default=None, alias="MA_PMO_REPORT_AS_OF")

    # the workspace of the CLI, the MCP server and background work (requests send X-Workspace)
    workspace: str = Field(default="default", alias="MA_PMO_WORKSPACE")

    # the portfolio used when a caller does not name one
    default_portfolio: str = Field(default="PORTFOLIO#2026-Q1", alias="MA_PMO_DEFAULT_PORTFOLIO")

    # folder with your own workflows, one JSON file each (see core/workflow.py)
    workflows_dir: str = Field(default="workflows", alias="MA_PMO_WORKFLOWS_DIR")

    # a run not heard from for this long may be resumed elsewhere (renewed at each step)
    run_lease_sec: int = Field(default=300, alias="MA_PMO_RUN_LEASE_SEC")

    # API
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    # API authentication (see docs/AUTH.md): off | api_key | oidc | custom
    auth_mode: str = Field(default="off", alias="MA_PMO_AUTH_MODE")
    # api_key mode: "name:role+role:key,..." — roles: viewer, operator, approver, admin
    api_keys: str = Field(default="", alias="MA_PMO_API_KEYS")
    # custom mode: "package.module:factory" returning an object with authenticate(request)
    authenticator: str = Field(default="", alias="MA_PMO_AUTHENTICATOR")
    # oidc mode (roadmap 18): the identity provider, the dashboard's client id, groups -> roles
    oidc_issuer: str = Field(default="", alias="MA_PMO_OIDC_ISSUER")
    oidc_audience: str = Field(default="", alias="MA_PMO_OIDC_AUDIENCE")
    oidc_role_map: str = Field(default="", alias="MA_PMO_OIDC_ROLE_MAP")
    oidc_groups_claim: str = Field(default="groups", alias="MA_PMO_OIDC_GROUPS_CLAIM")
    oidc_subject_claim: str = Field(default="email", alias="MA_PMO_OIDC_SUBJECT_CLAIM")
    oidc_scope: str = Field(default="openid email profile", alias="MA_PMO_OIDC_SCOPE")
    # a public demo: every caller can read, nobody can change anything (docs/AUTH.md)
    read_only: bool = Field(default=False, alias="MA_PMO_READ_ONLY")

    # where people using this installation get its source (AGPL section 13): set it to your own
    # repository when you run a modified version. The dashboard reads the same variable.
    source_url: str = Field(default="https://github.com/ma-pmo/ma-pmo-ext",
                            alias="MA_PMO_SOURCE_URL")

    # observability
    otel_enabled: bool = Field(default=False, alias="OTEL_ENABLED")
    otel_service_name: str = Field(default="ma-pmo", alias="OTEL_SERVICE_NAME")

    # default language for generated text and LLM output: en | ko
    default_lang: str = Field(default="en", alias="MA_PMO_LANG")

    # integrations (see docs/INTEGRATIONS.md): comma-separated names, e.g. "slack,jira"
    integrations: str = Field(default="", alias="MA_PMO_INTEGRATIONS")
    # which event types notifiers receive (comma-separated); empty = all
    notify_events: str = Field(default="", alias="MA_PMO_NOTIFY_EVENTS")
    integration_timeout_sec: float = Field(default=5.0, alias="MA_PMO_INTEGRATION_TIMEOUT")
    # base URL of the dashboard, used for links in notifications
    public_url: str = Field(default="http://localhost:3000", alias="MA_PMO_PUBLIC_URL")

    slack_webhook_url: str = Field(default="", alias="SLACK_WEBHOOK_URL")
    webhook_url: str = Field(default="", alias="MA_PMO_WEBHOOK_URL")

    jira_base_url: str = Field(default="", alias="JIRA_BASE_URL")
    jira_email: str = Field(default="", alias="JIRA_EMAIL")
    jira_api_token: str = Field(default="", alias="JIRA_API_TOKEN")
    # Jira project keys that form the portfolio, e.g. "PAY,DATA"
    jira_project_keys: str = Field(default="", alias="JIRA_PROJECT_KEYS")
    # custom field holding story points (used as effort when there is no time estimate)
    jira_story_points_field: str = Field(default="", alias="JIRA_STORY_POINTS_FIELD")

    # GitHub tracker: repositories that form the portfolio, e.g. "acme/api,acme/web"
    github_repos: str = Field(default="", alias="GITHUB_REPOS")
    github_token: str = Field(default="", alias="GITHUB_TOKEN")
    # Linear tracker: team keys that form the portfolio, e.g. "ENG,DATA"
    linear_api_key: str = Field(default="", alias="LINEAR_API_KEY")
    linear_team_keys: str = Field(default="", alias="LINEAR_TEAM_KEYS")

    # A7 retrieval: lexical (default) | vector; empty model = offline character n-gram vectors
    retriever: str = Field(default="lexical", alias="MA_PMO_RETRIEVER")
    embedding_model: str = Field(default="", alias="MA_PMO_EMBEDDING_MODEL")
    embedding_api_base: str = Field(default="", alias="MA_PMO_EMBEDDING_API_BASE")

    # resource calendars for A3: folder with one <resource_id>.ics per person (empty = off)
    calendar_dir: str = Field(default="", alias="MA_PMO_CALENDAR_DIR")


@lru_cache
def get_settings() -> Settings:
    return Settings()
