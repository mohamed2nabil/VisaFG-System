"""initial schema: people, batches, requests, applicants, auth, audit

Revision ID: 0001
Revises:
Create Date: 2026-12-05
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "operator",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("username", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(200)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_operator_username", "operator", ["username"], unique=True)

    op.create_table(
        "person",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("relationship", sa.String(80)),
        sa.Column("date_of_birth", sa.Date()),
        sa.Column("nationality", sa.String(80)),
        sa.Column("passport_number_enc", sa.Text()),
        sa.Column("passport_expiry", sa.Date()),
        sa.Column("notes", sa.Text()),
        sa.Column("archived_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_person_full_name", "person", ["full_name"])

    op.create_table(
        "request_batch",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("label", sa.String(200)),
        sa.Column("group_size", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("idempotency_key", sa.String(120)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_request_batch_idempotency_key", "request_batch", ["idempotency_key"], unique=True)

    op.create_table(
        "booking_request",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("batch_id", sa.String(36), sa.ForeignKey("request_batch.id", ondelete="SET NULL")),
        sa.Column("label", sa.String(200)),
        sa.Column("center", sa.String(120), nullable=False),
        sa.Column("date_preference", sa.String(20), nullable=False),
        sa.Column("preferred_date", sa.Date()),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("status_reason", sa.String(300)),
        sa.Column("idempotency_key", sa.String(120)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_booking_request_batch_id", "booking_request", ["batch_id"])
    op.create_index("ix_booking_request_status", "booking_request", ["status"])
    op.create_index(
        "ix_booking_request_idempotency_key", "booking_request", ["idempotency_key"], unique=True
    )

    op.create_table(
        "applicant",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "request_id",
            sa.String(36),
            sa.ForeignKey("booking_request.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("person_id", sa.String(36), sa.ForeignKey("person.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(80)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("request_id", "person_id", name="uq_applicant_request_person"),
        sa.UniqueConstraint("request_id", "position", name="uq_applicant_request_position"),
    )
    op.create_index("ix_applicant_request_id", "applicant", ["request_id"])
    op.create_index("ix_applicant_person_id", "applicant", ["person_id"])

    op.create_table(
        "request_batch_member",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "batch_id",
            sa.String(36),
            sa.ForeignKey("request_batch.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("person_id", sa.String(36), sa.ForeignKey("person.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("booking_request_id", sa.String(36), sa.ForeignKey("booking_request.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("batch_id", "person_id", name="uq_batch_member_person"),
        sa.UniqueConstraint("batch_id", "position", name="uq_batch_member_position"),
    )
    op.create_index("ix_request_batch_member_batch_id", "request_batch_member", ["batch_id"])
    op.create_index("ix_request_batch_member_person_id", "request_batch_member", ["person_id"])

    op.create_table(
        "audit_event",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("actor_type", sa.String(20), nullable=False),
        sa.Column("actor_id", sa.String(36)),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("object_type", sa.String(40), nullable=False),
        sa.Column("object_id", sa.String(36)),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("correlation_id", sa.String(64)),
        sa.Column("details", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_event_action", "audit_event", ["action"])
    op.create_index("ix_audit_event_object_id", "audit_event", ["object_id"])

    op.create_table(
        "owner_session",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "operator_id",
            sa.String(36),
            sa.ForeignKey("operator.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("last_seen_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_owner_session_token_hash", "owner_session", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_owner_session_token_hash", table_name="owner_session")
    op.drop_table("owner_session")
    op.drop_index("ix_audit_event_object_id", table_name="audit_event")
    op.drop_index("ix_audit_event_action", table_name="audit_event")
    op.drop_table("audit_event")
    op.drop_index("ix_request_batch_member_person_id", table_name="request_batch_member")
    op.drop_index("ix_request_batch_member_batch_id", table_name="request_batch_member")
    op.drop_table("request_batch_member")
    op.drop_index("ix_applicant_person_id", table_name="applicant")
    op.drop_index("ix_applicant_request_id", table_name="applicant")
    op.drop_table("applicant")
    op.drop_index("ix_booking_request_idempotency_key", table_name="booking_request")
    op.drop_index("ix_booking_request_status", table_name="booking_request")
    op.drop_index("ix_booking_request_batch_id", table_name="booking_request")
    op.drop_table("booking_request")
    op.drop_index("ix_request_batch_idempotency_key", table_name="request_batch")
    op.drop_table("request_batch")
    op.drop_index("ix_person_full_name", table_name="person")
    op.drop_table("person")
    op.drop_index("ix_operator_username", table_name="operator")
    op.drop_table("operator")
