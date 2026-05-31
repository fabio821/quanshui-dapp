"""Initial migration: Create users, verification_codes, and user_sessions tables.

Revision ID: 001
Revises: None
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all initial tables."""
    # --- Users table ---
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(50), nullable=True, comment="用户名"),
        sa.Column("mobile", sa.String(20), nullable=True, comment="手机号"),
        sa.Column("email", sa.String(100), nullable=True, comment="邮箱"),
        sa.Column("password_hash", sa.String(255), nullable=False, comment="密码哈希"),
        sa.Column("avatar", sa.String(500), nullable=True, default=None, comment="头像URL"),
        sa.Column("level", sa.SmallInteger(), nullable=False, server_default="1", comment="用户等级"),
        sa.Column("status", sa.SmallInteger(), nullable=False, server_default="1", comment="状态: 1=正常, 0=禁用"),
        sa.Column("register_source", sa.SmallInteger(), nullable=False, server_default="1", comment="注册来源: 1=手机, 2=邮箱, 3=微信"),
        sa.Column("login_fail_count", sa.Integer(), nullable=False, server_default="0", comment="登录失败次数"),
        sa.Column("lock_time", sa.DateTime(), nullable=True, comment="锁定时间"),
        sa.Column("last_login_time", sa.DateTime(), nullable=True, comment="最后登录时间"),
        sa.Column("last_login_ip", sa.String(45), nullable=True, comment="最后登录IP"),
        sa.Column("is_mobile_verified", sa.Boolean(), nullable=False, server_default="0", comment="手机是否已验证"),
        sa.Column("is_email_verified", sa.Boolean(), nullable=False, server_default="0", comment="邮箱是否已验证"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(), nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
        sa.UniqueConstraint("mobile"),
        sa.UniqueConstraint("email"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="用户表",
    )
    op.create_index("idx_users_mobile", "users", ["mobile"])
    op.create_index("idx_users_email", "users", ["email"])
    op.create_index("idx_users_username", "users", ["username"])
    op.create_index("idx_users_status", "users", ["status"])

    # --- Verification codes table ---
    op.create_table(
        "verification_codes",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("target", sa.String(100), nullable=False, comment="验证码目标(手机号/邮箱)"),
        sa.Column("code", sa.String(10), nullable=False, comment="验证码"),
        sa.Column("type", sa.String(30), nullable=False, comment="验证码类型: register/forgot_password/change_password/login"),
        sa.Column("channel", sa.String(10), nullable=False, server_default="sms", comment="发送渠道: sms/email"),
        sa.Column("expire_time", sa.DateTime(), nullable=False, comment="过期时间"),
        sa.Column("used", sa.Boolean(), nullable=False, server_default="0", comment="是否已使用"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="验证码表",
    )
    op.create_index("idx_vc_target", "verification_codes", ["target"])
    op.create_index("idx_vc_target_type", "verification_codes", ["target", "type"])

    # --- User sessions table ---
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column("session_token", sa.String(500), nullable=False, comment="Session令牌"),
        sa.Column("device_id", sa.String(100), nullable=True, comment="设备ID"),
        sa.Column("ip_address", sa.String(45), nullable=True, comment="IP地址"),
        sa.Column("user_agent", sa.Text(), nullable=True, comment="User-Agent"),
        sa.Column("expire_time", sa.DateTime(), nullable=False, comment="过期时间"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1", comment="是否有效"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_token"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="用户会话表",
    )
    op.create_index("idx_us_user_id", "user_sessions", ["user_id"])
    op.create_index("idx_us_active", "user_sessions", ["is_active"])


def downgrade() -> None:
    """Drop all tables created in upgrade."""
    op.drop_table("user_sessions")
    op.drop_table("verification_codes")
    op.drop_table("users")
