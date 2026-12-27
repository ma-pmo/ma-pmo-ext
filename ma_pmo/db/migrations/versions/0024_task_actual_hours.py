# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Hours logged on each task, for CPI and EAC (roadmap 13, step 4).

Revision ID: 0024_task_actual_hours
Revises: 0023_risk_assessment
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0024_task_actual_hours"
down_revision = "0023_risk_assessment"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("task") as batch:
        batch.add_column(sa.Column("actual_hours", sa.Float(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("task") as batch:
        batch.drop_column("actual_hours")
