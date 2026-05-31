"""Migration 011: Add merchant/settlement system tables.

Revision ID: 011
Revises: 010
Create Date: 2026-05-31
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.types import DECIMAL


# revision identifiers
revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # === merchants table ===
    op.create_table(
        "merchants",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False, comment="商户名称"),
        sa.Column("contact_name", sa.String(50), nullable=True, comment="联系人"),
        sa.Column("contact_phone", sa.String(20), nullable=True, comment="联系电话"),
        sa.Column("balance_settle_mode", sa.SmallInteger(), nullable=False, server_default="1",
                  comment="1:即时到账(微信分账) 2:到账提现(内部余额)"),
        sa.Column("sub_mch_id", sa.String(50), nullable=True, comment="微信子商户号(分账收款方)"),
        sa.Column("commission_rate", DECIMAL(5, 2), nullable=False, server_default="0.00",
                  comment="平台佣金比例(%)"),
        sa.Column("status", sa.SmallInteger(), nullable=False, server_default="1",
                  comment="1:正常 0:禁用"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(),
                  onupdate=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # === merchant_balances table ===
    op.create_table(
        "merchant_balances",
        sa.Column("merchant_id", sa.BigInteger(), nullable=False),
        sa.Column("balance", DECIMAL(16, 2), nullable=False, server_default="0.00",
                  comment="总余额(含冻结)"),
        sa.Column("withdrawable", DECIMAL(16, 2), nullable=False, server_default="0.00",
                  comment="可提现余额"),
        sa.Column("frozen_balance", DECIMAL(16, 2), nullable=False, server_default="0.00",
                  comment="冻结余额(提现处理中)"),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(),
                  onupdate=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("merchant_id"),
    )

    # === merchant_balance_records table ===
    op.create_table(
        "merchant_balance_records",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("merchant_id", sa.BigInteger(), nullable=False, index=True),
        sa.Column("order_id", sa.BigInteger(), nullable=False),
        sa.Column("amount", DECIMAL(10, 2), nullable=False),
        sa.Column("source_type", sa.SmallInteger(), nullable=False, server_default="1",
                  comment="1:余额消费到账 2:周期结算到账 3:提现"),
        sa.Column("status", sa.SmallInteger(), nullable=False, server_default="0",
                  comment="0:待入账 1:已入账 2:已提现"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("settle_time", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_merchant_balance_records_merchant", "merchant_balance_records",
                    ["merchant_id"])
    op.create_index("idx_merchant_balance_records_order", "merchant_balance_records",
                    ["order_id"])

    # === merchant_withdraw_requests table ===
    op.create_table(
        "merchant_withdraw_requests",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("merchant_id", sa.BigInteger(), nullable=False, index=True),
        sa.Column("amount", DECIMAL(10, 2), nullable=False),
        sa.Column("withdraw_type", sa.SmallInteger(), nullable=False, server_default="1",
                  comment="1:提现到微信商户号 2:提现到银行卡"),
        sa.Column("status", sa.SmallInteger(), nullable=False, server_default="0",
                  comment="0:待审核 1:处理中 2:已完成 3:已拒绝"),
        sa.Column("bank_card_no", sa.String(50), nullable=True, comment="银行卡号"),
        sa.Column("bank_name", sa.String(100), nullable=True, comment="开户行"),
        sa.Column("sub_mch_id", sa.String(50), nullable=True, comment="微信子商户号"),
        sa.Column("remark", sa.String(500), nullable=True, comment="审核备注"),
        sa.Column("handled_by", sa.BigInteger(), nullable=True, comment="处理人(管理员ID)"),
        sa.Column("handled_at", sa.DateTime(), nullable=True),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(),
                  onupdate=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # === settlement_orders table ===
    op.create_table(
        "settlement_orders",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("order_no", sa.String(64), nullable=False, unique=True, index=True,
                  comment="结算订单号"),
        sa.Column("merchant_id", sa.BigInteger(), nullable=False, index=True),
        sa.Column("user_id", sa.BigInteger(), nullable=True, index=True),
        sa.Column("biz_type", sa.String(20), nullable=False,
                  comment="业务类型: balance_consumption/shopping/commission"),
        sa.Column("total_amount", DECIMAL(16, 2), nullable=False),
        sa.Column("balance_amount", DECIMAL(16, 2), nullable=False, server_default="0.00"),
        sa.Column("platform_fee", DECIMAL(16, 2), nullable=False, server_default="0.00"),
        sa.Column("merchant_share", DECIMAL(16, 2), nullable=False, server_default="0.00"),
        sa.Column("settle_mode", sa.SmallInteger(), nullable=False, server_default="1",
                  comment="1:即时到账(微信分账) 2:到账提现(内部余额)"),
        sa.Column("settle_type", sa.String(20), nullable=True,
                  comment="结算类型: instant/account_balance/shopping_periodic"),
        sa.Column("status", sa.SmallInteger(), nullable=False, server_default="0",
                  comment="0:待支付 1:已支付 2:已确认收货 3:已结算/已分账 4:已完成"),
        sa.Column("sharing_no", sa.String(64), nullable=True, comment="微信分账单号"),
        sa.Column("transaction_id", sa.String(64), nullable=True, comment="微信交易单号"),
        sa.Column("paid_at", sa.DateTime(), nullable=True),
        sa.Column("confirm_time", sa.DateTime(), nullable=True),
        sa.Column("settle_time", sa.DateTime(), nullable=True),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(),
                  onupdate=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_settlement_orders_merchant", "settlement_orders", ["merchant_id"])
    op.create_index("idx_settlement_orders_user", "settlement_orders", ["user_id"])


def downgrade() -> None:
    op.drop_table("settlement_orders")
    op.drop_table("merchant_withdraw_requests")
    op.drop_table("merchant_balance_records")
    op.drop_table("merchant_balances")
    op.drop_table("merchants")
