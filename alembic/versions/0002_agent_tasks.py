"""agents, enrollment codes, and durable task leases

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-05
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agent",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("capabilities", sa.JSON()),
        sa.Column("last_state", sa.String(20)),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_agent_token_hash", "agent", ["token_hash"], unique=True)
    op.create_index("ix_agent_status", "agent", ["status"])

    op.create_table(
        "enrollment_code",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("purpose", sa.String(20), nullable=False),
        sa.Column("created_by", sa.String(36)),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
        sa.Column("agent_id", sa.String(36), sa.ForeignKey("agent.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_enrollment_code_code_hash", "enrollment_code", ["code_hash"], unique=True)

    op.create_table(
        "task",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "request_id",
            sa.String(36),
            sa.ForeignKey("booking_request.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("agent_id", sa.String(36), sa.ForeignKey("agent.id", ondelete="SET NULL")),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("state", sa.String(30), nullable=False),
        sa.Column("idempotency_key", sa.String(120)),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("payload", sa.JSON()),
        sa.Column("last_error_code", sa.String(60)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_task_request_id", "task", ["request_id"])
    op.create_index("ix_task_agent_id", "task", ["agent_id"])
    op.create_index("ix_task_state", "task", ["state"])
    op.create_index("ix_task_idempotency_key", "task", ["idempotency_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_task_idempotency_key", table_name="task")
    op.drop_index("ix_task_state", table_name="task")
    op.drop_index("ix_task_agent_id", table_name="task")
    op.drop_index("ix_task_request_id", table_name="task")
    op.drop_table("task")
    op.drop_index("ix_enrollment_code_code_hash", table_name="enrollment_code")
    op.drop_table("enrollment_code")
    op.drop_index("ix_agent_status", table_name="agent")
    op.drop_index("ix_agent_token_hash", table_name="agent")
    op.drop_table("agent")
