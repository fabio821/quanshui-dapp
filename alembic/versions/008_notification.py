"""Create notification and notification_templates tables.

Revision ID: 008
Revises: 007
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create notification tables."""

    # --- Templates ---
    op.create_table(
        "notification_templates",
        sa.Column("id", sa.SmallInteger(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(50), nullable=False, unique=True, comment="模板编码"),
        sa.Column("title_template", sa.String(200), nullable=False,
                  comment="标题模板(支持{placeholder})"),
        sa.Column("content_template", sa.Text(), nullable=False,
                  comment="内容模板(支持{placeholder})"),
        sa.Column("notification_type", sa.String(50), nullable=False,
                  server_default="system", comment="通知类型"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="通知模板表",
    )

    # --- Notifications ---
    op.create_table(
        "notifications",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="接收用户ID"),
        sa.Column("title", sa.String(200), nullable=False, comment="通知标题"),
        sa.Column("content", sa.Text(), nullable=False, comment="通知内容"),
        sa.Column("notification_type", sa.String(50), nullable=False,
                  server_default="system", comment="通知类型"),
        sa.Column("is_read", sa.Boolean(), nullable=False,
                  server_default="0", comment="是否已读"),
        sa.Column("reference_id", sa.String(100), nullable=True,
                  comment="关联业务ID"),
        sa.Column("reference_type", sa.String(50), nullable=True,
                  comment="关联业务类型"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="用户通知表",
    )
    op.create_index("idx_notif_user", "notifications", ["user_id"])
    op.create_index("idx_notif_read", "notifications", ["is_read"])
    op.create_index(
        "idx_notif_user_read", "notifications", ["user_id", "is_read"],
    )
    op.create_index(
        "idx_notif_user_type", "notifications", ["user_id", "notification_type"],
    )


def downgrade() -> None:
    """Drop notification tables."""
    op.drop_table("notifications")
    op.drop_table("notification_templates")
