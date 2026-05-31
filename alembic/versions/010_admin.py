"""Create admin tables.

Revision ID: 010
Revises: 009
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table("admin_users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(50), nullable=False, unique=True, comment="用户名"),
        sa.Column("password_hash", sa.String(200), nullable=False, comment="密码哈希"),
        sa.Column("role", sa.String(20), nullable=False, server_default="admin", comment="角色: super_admin/admin/operator"),
        sa.Column("status", sa.String(20), nullable=False, server_default="active", comment="状态: active/inactive"),
        sa.Column("last_login", sa.DateTime(), nullable=True, comment="最后登录时间"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4", mysql_collate="utf8mb4_unicode_ci", comment="管理员表",
    )
    op.create_table("admin_operation_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("admin_id", sa.BigInteger(), nullable=False, comment="管理员ID"),
        sa.Column("admin_username", sa.String(50), nullable=True, comment="管理员用户名"),
        sa.Column("action", sa.String(50), nullable=False, comment="操作"),
        sa.Column("target_type", sa.String(50), nullable=False, comment="操作对象类型"),
        sa.Column("target_id", sa.String(100), nullable=True, comment="操作对象ID"),
        sa.Column("detail", sa.Text(), nullable=True, comment="操作详情"),
        sa.Column("ip_address", sa.String(50), nullable=True, comment="IP地址"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4", mysql_collate="utf8mb4_unicode_ci", comment="操作日志表",
    )
    op.create_index("idx_admin_log_admin", "admin_operation_logs", ["admin_id"])
    op.create_table("banners",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(200), nullable=False, comment="横幅标题"),
        sa.Column("image", sa.String(500), nullable=False, comment="图片URL"),
        sa.Column("link", sa.String(500), nullable=True, comment="跳转链接"),
        sa.Column("sort_order", sa.SmallInteger(), nullable=False, server_default="0", comment="排序"),
        sa.Column("status", sa.String(20), nullable=False, server_default="active", comment="状态"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4", mysql_collate="utf8mb4_unicode_ci", comment="Banner表",
    )
    op.create_table("announcements",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(200), nullable=False, comment="公告标题"),
        sa.Column("content", sa.Text(), nullable=False, comment="公告内容"),
        sa.Column("announcement_type", sa.String(30), nullable=False, server_default="system", comment="类型"),
        sa.Column("status", sa.String(20), nullable=False, server_default="active", comment="状态"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4", mysql_collate="utf8mb4_unicode_ci", comment="公告表",
    )


def downgrade() -> None:
    op.drop_table("announcements")
    op.drop_table("banners")
    op.drop_table("admin_operation_logs")
    op.drop_table("admin_users")
