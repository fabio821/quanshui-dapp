"""Create payment_orders table.

Revision ID: 005
Revises: 004
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create payment_orders table."""
    op.create_table(
        "payment_orders",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column(
            "order_id", sa.String(64), nullable=False, unique=True,
            comment="业务订单号",
        ),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column(
            "total_amount", sa.DECIMAL(16, 2), nullable=False,
            comment="总金额",
        ),
        sa.Column(
            "cash_amount", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="现金支付金额",
        ),
        sa.Column(
            "balance_amount", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="余额支付金额",
        ),
        sa.Column(
            "cash_channel", sa.String(20), nullable=True,
            comment="现金渠道: alipay/wechat",
        ),
        sa.Column(
            "status", sa.String(20), nullable=False,
            server_default="pending",
            comment="状态: pending/paid/failed/refunded",
        ),
        sa.Column("paid_at", sa.DateTime(), nullable=True, comment="支付完成时间"),
        sa.Column(
            "create_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="创建时间",
        ),
        sa.Column(
            "update_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="更新时间",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="支付订单表",
    )
    op.create_index("idx_pay_order_id", "payment_orders", ["order_id"], unique=True)
    op.create_index("idx_pay_user_id", "payment_orders", ["user_id"])
    op.create_index("idx_pay_status", "payment_orders", ["status"])


def downgrade() -> None:
    """Drop payment_orders table."""
    op.drop_table("payment_orders")
