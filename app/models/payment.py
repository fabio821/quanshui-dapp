"""SQLAlchemy ORM model for payment orders."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from sqlalchemy.types import DECIMAL


class PaymentOrder(Base):
    """Payment order — hybrid cash + balance payment tracking."""

    __tablename__ = "payment_orders"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True, comment="业务订单号"
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    total_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, comment="总金额"
    )
    cash_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="现金支付金额(支付宝/微信)",
    )
    balance_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="余额支付金额",
    )
    cash_channel: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="现金渠道: alipay/wechat"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending",
        comment="状态: pending/paid/failed/refunded",
    )
    paid_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="支付完成时间"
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
            f"<PaymentOrder(order_id={self.order_id}, user_id={self.user_id}, "
            f"total={self.total_amount}, status={self.status})>"
        )
