"""task retry scheduling and cancellation metadata (T7.1)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-05
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("task") as batch:
        batch.add_column(sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5"))
        batch.add_column(sa.Column("next_attempt_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    with op.batch_alter_table("task") as batch:
        batch.drop_column("next_attempt_at")
        batch.drop_column("max_attempts")
