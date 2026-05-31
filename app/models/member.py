"""SQLAlchemy ORM models for user experience, levels, and checkin."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserExp(Base):
    """User experience and level tracking.

    One record per user, created on first checkin or exp gain.
    """

    __tablename__ = "user_exp"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, unique=True, index=True, comment="用户ID"
    )
    level: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1", comment="当前等级"
    )
    total_exp: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="累计经验值"
    )
    current_exp: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="当前等级经验值"
    )
    checkin_streak: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="连续签到天数"
    )
    total_checkins: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="累计签到次数"
    )
    last_checkin_date: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True, comment="最后签到日期"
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
        return (
            f"<UserExp(user_id={self.user_id}, level={self.level}, "
            f"exp={self.current_exp}, streak={self.checkin_streak})>"
        )


class ExpLog(Base):
    """Experience change log."""

    __tablename__ = "exp_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    amount: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="经验变动数量(正=增加,负=减少)"
    )
    source: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="经验来源: checkin/game/achievement/admin/etc"
    )
    reference_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="关联业务ID"
    )
    note: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="备注"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<ExpLog(id={self.id}, user_id={self.user_id}, "
            f"amount={self.amount}, source={self.source})>"
        )


class LevelBenefit(Base):
    """Level configuration and benefits.

    Seeded with 6 levels on migration.
    """

    __tablename__ = "level_benefits"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    level: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, unique=True, comment="等级(1-6)"
    )
    level_name: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="等级名称"
    )
    min_exp: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="本级最低经验值"
    )
    max_exp: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="本级最高经验值(0=无上限)"
    )
    benefits: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="权益描述(JSON)"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<LevelBenefit(level={self.level}, name={self.level_name})>"
        )
