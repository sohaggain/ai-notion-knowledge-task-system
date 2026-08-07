"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-08-07
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    meeting_status = postgresql.ENUM(
        "received", "summarized", "notion_created", "pending_approval",
        "approved", "rejected", "tasks_created", "notified", "failed",
        name="meeting_status",
    )
    action_item_status = postgresql.ENUM(
        "pending", "created", "skipped", "failed", name="action_item_status"
    )
    meeting_status.create(op.get_bind(), checkfirst=True)
    action_item_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "meetings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("external_meeting_id", sa.String(255), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("attendees", sa.JSON(), nullable=False),
        sa.Column("raw_transcript", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("notion_page_id", sa.String(255), nullable=True),
        sa.Column("notion_page_url", sa.String(1000), nullable=True),
        sa.Column("status", meeting_status, nullable=False),
        sa.Column("approval_token", sa.String(64), nullable=True, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("external_meeting_id", name="uq_meetings_external_id"),
    )
    op.create_index("ix_meetings_external_meeting_id", "meetings", ["external_meeting_id"])

    op.create_table(
        "action_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("owner", sa.String(255), nullable=True),
        sa.Column("due_date", sa.String(50), nullable=True),
        sa.Column("priority", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("external_task_id", sa.String(255), nullable=True),
        sa.Column("external_task_url", sa.String(1000), nullable=True),
        sa.Column("status", action_item_status, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "audit_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("meeting_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("audit_log")
    op.drop_table("action_items")
    op.drop_table("meetings")
    postgresql.ENUM(name="action_item_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="meeting_status").drop(op.get_bind(), checkfirst=True)
