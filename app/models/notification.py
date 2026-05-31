"""SQLAlchemy ORM models for notifications."""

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


class NotificationTemplate(Base):
    """Reusable notification template."""

    __tablename__ = "notification_templates"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="模板编码"
    )
    title_template: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="标题模板(支持{placeholder})"
    )
    content_template: Mapped[str] = mapped_column(
        Text, nullable=False, comment="内容模板(支持{placeholder})"
    )
    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="system", server_default="system",
        comment="通知类型: system/order/game/checkin/promotion/etc",
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return f"<NotificationTemplate(code={self.code}, type={self.notification_type})>"


class Notification(Base):
    """User notification."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="接收用户ID"
    )
    title: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="通知标题"
    )
    content: Mapped[str] = mapped_column(
        Text, nullable=False, comment="通知内容"
    )
    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="system", server_default="system",
        comment="通知类型: system/order/game/checkin/promotion/etc",
    )
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0",
        comment="是否已读",
    )
    reference_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="关联业务ID"
    )
    reference_type: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="关联业务类型"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<Notification(id={self.id}, user_id={self.user_id}, "
            f"type={self.notification_type}, read={self.is_read})>"
        )
