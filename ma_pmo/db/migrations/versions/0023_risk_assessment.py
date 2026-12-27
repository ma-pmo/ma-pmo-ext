# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""A4's assessment on each risk: probability, interval and reasons (roadmap 13, step 2).

Revision ID: 0023_risk_assessment
Revises: 0022_raid_items
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0023_risk_assessment"
down_revision = "0022_raid_items"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("risk") as batch:
        batch.add_column(sa.Column("assessment", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("risk") as batch:
        batch.drop_column("assessment")
