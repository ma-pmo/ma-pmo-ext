# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""RAID items: risks, assumptions, issues and dependencies people track (UI/UX phase 3).

Revision ID: 0022_raid_items
Revises: 0021_approval_signoffs
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0022_raid_items"
down_revision = "0021_approval_signoffs"
branch_labels = None
depends_on = None

RULE = ("current_setting('ma_pmo.all_workspaces', true) = 'on' "
        "OR workspace_id = current_setting('ma_pmo.workspace', true)")


def upgrade() -> None:
    op.create_table(
        "raid_item",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("project_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("owner", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("resolution", sa.Text(), nullable=False),
        sa.Column("actions", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.Column("workspace_id", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspace.id"],
                                name="raid_item_workspace_id_fkey"),
        sa.PrimaryKeyConstraint("id", name="raid_item_pkey"),
        sa.UniqueConstraint("workspace_id", "key", name="uq_raid_item_key"),
    )
    op.create_index("ix_raid_item_workspace_id", "raid_item", ["workspace_id"])
    if op.get_bind().dialect.name == "postgresql":  # same isolation as 0007
        op.execute("ALTER TABLE raid_item ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE raid_item FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY workspace_isolation ON raid_item USING ({RULE}) "
                   f"WITH CHECK ({RULE})")


def downgrade() -> None:
    op.drop_index("ix_raid_item_workspace_id", table_name="raid_item")
    op.drop_table("raid_item")
