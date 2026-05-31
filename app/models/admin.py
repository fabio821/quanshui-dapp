"""SQLAlchemy ORM models for admin module."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AdminUser(Base):
    """Admin backend user."""

    __tablename__ = "admin_users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="用户名"
    )
    password_hash: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="密码哈希"
    )
    role: Mapped[str] = mapped_column(
        String(20), nullable=False, default="admin", server_default="admin",
        comment="角色: super_admin/admin/operator",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active",
        comment="状态: active/inactive",
    )
    last_login: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="最后登录时间"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(),
        nullable=False, comment="更新时间",
    )


class AdminOperationLog(Base):
    """Admin operation audit log."""

    __tablename__ = "admin_operation_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="管理员ID"
    )
    admin_username: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="管理员用户名"
    )
    action: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="操作: create/update/delete/settle/etc"
    )
    target_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="操作对象类型: user/game/product/banner/etc"
    )
    target_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="操作对象ID"
    )
    detail: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="操作详情(JSON)"
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="IP地址"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )


class Banner(Base):
    """Homepage carousel banner."""

    __tablename__ = "banners"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="横幅标题"
    )
    image: Mapped[str] = mapped_column(
        String(500), nullable=False, comment="图片URL"
    )
    link: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="跳转链接"
    )
    sort_order: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0, server_default="0",
        comment="排序序号",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active",
        comment="状态: active/inactive",
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(),
        nullable=False, comment="更新时间",
    )


class Announcement(Base):
    """System announcement."""

    __tablename__ = "announcements"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="公告标题"
    )
    content: Mapped[str] = mapped_column(
        Text, nullable=False, comment="公告内容"
    )
    announcement_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="system", server_default="system",
        comment="类型: system/activity/notice",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active",
        comment="状态: active/inactive",
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(),
        nullable=False, comment="更新时间",
    )
