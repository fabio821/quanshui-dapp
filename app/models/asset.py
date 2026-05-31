"""SQLAlchemy ORM models for user assets and asset logs."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from sqlalchemy.types import DECIMAL


class UserAssets(Base):
    """User asset account — tracks all 5 asset types for each user."""

    __tablename__ = "user_assets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, unique=True, index=True, comment="用户ID"
    )
    drop_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="水滴余额",
    )
    quan_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="泉晶余额",
    )
    balance: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="余额(元)",
    )
    game_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="游戏币",
    )
    gold: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0",
        comment="金币",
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
            f"<UserAssets(user_id={self.user_id}, drop={self.drop_balance}, "
            f"quan={self.quan_balance}, bal={self.balance}, "
            f"game={self.game_balance}, gold={self.gold})>"
        )

    def to_dict(self) -> dict:
        return {
            "drop_balance": float(self.drop_balance),
            "quan_balance": float(self.quan_balance),
            "balance": float(self.balance),
            "game_balance": float(self.game_balance),
            "gold": self.gold,
        }


class AssetLog(Base):
    """Asset transaction log — records every asset operation."""

    __tablename__ = "asset_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    asset_type: Mapped[str] = mapped_column(
        String(30), nullable=False, comment="资产类型: drop/quan/balance/game/gold"
    )
    change_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, comment="变动数量(正=增加,负=减少)"
    )
    balance_before: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, comment="变动前余额"
    )
    balance_after: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, comment="变动后余额"
    )
    operation_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="操作类型: mint_quan/mint_balance/redeem/checkin_reward/game_bet/game_payout/admin/etc"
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
            f"<AssetLog(id={self.id}, user_id={self.user_id}, "
            f"type={self.operation_type}, amount={self.change_amount})>"
        )
