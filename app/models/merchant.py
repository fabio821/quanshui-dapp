"""SQLAlchemy ORM models for merchant/settlement system."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from sqlalchemy.types import DECIMAL


class Merchant(Base):
    """合作商/商户 - 含结算模式配置."""

    __tablename__ = "merchants"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="商户名称"
    )
    contact_name: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="联系人"
    )
    contact_phone: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="联系电话"
    )
    # 结算模式
    balance_settle_mode: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1",
        comment="1:即时到账(微信分账) 2:到账提现(内部余额)"
    )
    # 微信分账相关
    sub_mch_id: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="微信子商户号(分账收款方)"
    )
    commission_rate: Mapped[Decimal] = mapped_column(
        DECIMAL(5, 2), nullable=False, default=0, server_default="0.00",
        comment="平台佣金比例(%)"
    )
    # 状态
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, server_default="1",
        comment="1:正常 0:禁用"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(),
        nullable=False, comment="更新时间"
    )

    def __repr__(self) -> str:
        return f"<Merchant(id={self.id}, name={self.name})>"


class MerchantBalance(Base):
    """合作商内部余额账户."""

    __tablename__ = "merchant_balances"

    merchant_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, comment="商户ID"
    )
    balance: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="总余额(含冻结)"
    )
    withdrawable: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="可提现余额"
    )
    frozen_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="冻结余额(提现处理中)"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(),
        nullable=False, comment="更新时间"
    )

    def __repr__(self) -> str:
        return (
            f"<MerchantBalance(merchant_id={self.merchant_id}, "
            f"balance={self.balance}, withdrawable={self.withdrawable})>"
        )


class MerchantBalanceRecord(Base):
    """余额到账记录表（合作商余额入账与提现记录）."""

    __tablename__ = "merchant_balance_records"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    merchant_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="商户ID"
    )
    order_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, comment="关联订单ID"
    )
    amount: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 2), nullable=False, comment="金额"
    )
    source_type: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1,
        comment="1:余额消费到账 2:周期结算到账 3:提现"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0,
        comment="0:待入账 1:已入账 2:已提现"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    settle_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="到账/结算时间"
    )

    def __repr__(self) -> str:
        return (
            f"<MerchantBalanceRecord(merchant_id={self.merchant_id}, "
            f"amount={self.amount}, status={self.status})>"
        )


class MerchantWithdrawRequest(Base):
    """合作商提现申请表."""

    __tablename__ = "merchant_withdraw_requests"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    merchant_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="商户ID"
    )
    amount: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 2), nullable=False, comment="提现金额"
    )
    withdraw_type: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1,
        comment="1:提现到微信商户号 2:提现到银行卡"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0,
        comment="0:待审核 1:处理中 2:已完成 3:已拒绝"
    )
    # 银行卡信息 (withdraw_type=2时)
    bank_card_no: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="银行卡号"
    )
    bank_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="开户行"
    )
    # 微信商户号信息 (withdraw_type=1时)
    sub_mch_id: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="微信子商户号"
    )
    # 处理信息
    remark: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="审核备注"
    )
    handled_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, nullable=True, comment="处理人(管理员ID)"
    )
    handled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="处理时间"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(),
        nullable=False, comment="更新时间"
    )

    def __repr__(self) -> str:
        return (
            f"<MerchantWithdrawRequest(id={self.id}, merchant_id={self.merchant_id}, "
            f"amount={self.amount}, status={self.status})>"
        )


class SettlementOrder(Base):
    """结算中心统一订单表（统一管理所有结算订单）."""

    __tablename__ = "settlement_orders"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True, comment="结算订单号"
    )
    merchant_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="商户ID"
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, nullable=True, index=True, comment="用户ID（余额消费时）"
    )
    biz_type: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="业务类型: balance_consumption/shopping/commission"
    )
    # 金额
    total_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, comment="总金额"
    )
    balance_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="余额支付金额"
    )
    platform_fee: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="平台佣金"
    )
    merchant_share: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="商户应得金额"
    )
    # 结算模式
    settle_mode: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1,
        comment="1:即时到账(微信分账) 2:到账提现(内部余额)"
    )
    settle_type: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="结算类型: instant/account_balance/shopping_periodic"
    )
    # 状态
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0,
        comment="0:待支付 1:已支付(待确认收货) 2:已确认收货 3:已结算/已分账 4:已完成"
    )
    # 分账信息
    sharing_no: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, comment="微信分账单号"
    )
    transaction_id: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, comment="微信交易单号"
    )
    # 时间戳
    paid_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="支付时间"
    )
    confirm_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="确认收货时间"
    )
    settle_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="结算时间"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(),
        nullable=False, comment="更新时间"
    )

    def __repr__(self) -> str:
        return (
            f"<SettlementOrder(order_no={self.order_no}, "
            f"total={self.total_amount}, status={self.status})>"
        )
