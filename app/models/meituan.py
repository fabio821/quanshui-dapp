"""SQLAlchemy ORM model for Meituan business travel orders."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from sqlalchemy.types import DECIMAL


class MeituanOrder(Base):
    """Meituan business travel order — hotels, food, flights, trains."""

    __tablename__ = "meituan_orders"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    biz_type: Mapped[str] = mapped_column(
        String(20), nullable=False,
        comment="业务类型: hotel/food/flight/train",
    )
    order_no: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True, comment="平台订单号"
    )
    meituan_order_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="美团侧订单ID"
    )
    total_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="总金额",
    )
    cash_paid: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="现金支付",
    )
    balance_paid: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="余额支付",
    )
    reach_half: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0",
        comment="是否已达半额条件",
    )
    bonus_points: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0",
        comment="获得积分",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending",
        comment="状态: pending/confirmed/completed/cancelled/refunded",
    )
    detail: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="订单详情(JSON)"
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
            f"<MeituanOrder(order_no={self.order_no}, user_id={self.user_id}, "
            f"type={self.biz_type}, status={self.status})>"
        )
