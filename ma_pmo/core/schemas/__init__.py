# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Structured message and payload schemas (Pydantic v2, `.v1` versioning enforced)."""
from ma_pmo.core.schemas.message import AgentMessage, Intent, MessagePayload

__all__ = ["AgentMessage", "Intent", "MessagePayload"]
