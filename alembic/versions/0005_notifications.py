"""redacted deduplicated notifications (T7.4)

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-05
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "notification",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column(
            "request_id",
            sa.String(36),
            sa.ForeignKey("booking_request.id", ondelete="CASCADE"),
        ),
        sa.Column("dedupe_key", sa.String(200), nullable=False),
        sa.Column("message", sa.String(400), nullable=False),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_notification_kind", "notification", ["kind"])
    op.create_index("ix_notification_request_id", "notification", ["request_id"])
    op.create_index("ix_notification_dedupe_key", "notification", ["dedupe_key"], unique=True)
    op.create_index("ix_notification_state", "notification", ["state"])


def downgrade() -> None:
    op.drop_index("ix_notification_state", table_name="notification")
    op.drop_index("ix_notification_dedupe_key", table_name="notification")
    op.drop_index("ix_notification_request_id", table_name="notification")
    op.drop_index("ix_notification_kind", table_name="notification")
    op.drop_table("notification")
