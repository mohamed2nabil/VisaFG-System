"""normalized availability sightings (T7.3)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-05
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "availability_sighting",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "request_id",
            sa.String(36),
            sa.ForeignKey("booking_request.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(60), nullable=False),
        sa.Column("center", sa.String(120), nullable=False),
        sa.Column("slot_key", sa.String(200), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("at", sa.String(5), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("source", sa.String(80), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("request_id", "slot_key", name="uq_sighting_request_slot"),
    )
    op.create_index("ix_availability_sighting_request_id", "availability_sighting", ["request_id"])
    op.create_index("ix_availability_sighting_slot_key", "availability_sighting", ["slot_key"])


def downgrade() -> None:
    op.drop_index("ix_availability_sighting_slot_key", table_name="availability_sighting")
    op.drop_index("ix_availability_sighting_request_id", table_name="availability_sighting")
    op.drop_table("availability_sighting")
