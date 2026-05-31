"""SQLAlchemy ORM models for user authentication and sessions."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Integer,
    SmallInteger,
    String,
    Text,
    BigInteger,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    """User account model.

    Stores authentication credentials, profile information, and account status.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[Optional[str]] = mapped_column(
        String(50), unique=True, nullable=True, comment="用户名"
    )
    mobile: Mapped[Optional[str]] = mapped_column(
        String(20), unique=True, nullable=True, comment="手机号"
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(100), unique=True, nullable=True, comment="邮箱"
    )
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="密码哈希"
    )
    avatar: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, default=None, comment="头像URL"
    )
    level: Mapped[int] = mapped_column(
        SmallInteger, default=1, nullable=False, comment="用户等级"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, default=1, nullable=False, comment="状态: 1=正常, 0=禁用"
    )
    register_source: Mapped[int] = mapped_column(
        SmallInteger, default=1, nullable=False, comment="注册来源: 1=手机, 2=邮箱, 3=微信"
    )
    login_fail_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="登录失败次数"
    )
    lock_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="锁定时间"
    )
    last_login_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="最后登录时间"
    )
    last_login_ip: Mapped[Optional[str]] = mapped_column(
        String(45), nullable=True, comment="最后登录IP"
    )
    is_mobile_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="手机是否已验证"
    )
    is_email_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="邮箱是否已验证"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username}, mobile={self.mobile})>"

    def to_dict(self) -> dict:
        """Convert user to a dictionary for API responses."""
        return {
            "id": self.id,
            "username": self.username,
            "mobile": self.mobile,
            "email": self.email,
            "avatar": self.avatar,
            "level": self.level,
            "status": self.status,
            "register_source": self.register_source,
            "is_mobile_verified": self.is_mobile_verified,
            "is_email_verified": self.is_email_verified,
            "last_login_time": self.last_login_time.isoformat() if self.last_login_time else None,
            "last_login_ip": self.last_login_ip,
            "create_time": self.create_time.isoformat() if self.create_time else None,
        }


class VerificationCode(Base):
    """Verification code model for SMS/email verification."""

    __tablename__ = "verification_codes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    target: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True, comment="验证码目标(手机号/邮箱)"
    )
    code: Mapped[str] = mapped_column(
        String(10), nullable=False, comment="验证码"
    )
    type: Mapped[str] = mapped_column(
        String(30), nullable=False, comment="验证码类型: register/forgot_password/change_password/login"
    )
    channel: Mapped[str] = mapped_column(
        String(10), nullable=False, default="sms", comment="发送渠道: sms/email"
    )
    expire_time: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="过期时间"
    )
    used: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否已使用"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<VerificationCode(id={self.id}, target={self.target}, "
            f"type={self.type}, used={self.used})>"
        )


class UserSession(Base):
    """User session model for refresh token tracking and device management."""

    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    session_token: Mapped[str] = mapped_column(
        String(500), nullable=False, unique=True, comment="Session令牌"
    )
    device_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="设备ID"
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45), nullable=True, comment="IP地址"
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="User-Agent"
    )
    expire_time: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="过期时间"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="是否有效"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<UserSession(id={self.id}, user_id={self.user_id}, "
            f"active={self.is_active})>"
        )
