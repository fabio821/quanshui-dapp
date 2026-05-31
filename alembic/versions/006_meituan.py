"""Create meituan_orders table.

Revision ID: 006
Revises: 005
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create meituan_orders table."""
    op.create_table(
        "meituan_orders",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column(
            "biz_type", sa.String(20), nullable=False,
            comment="业务类型: hotel/food/flight/train",
        ),
        sa.Column(
            "order_no", sa.String(64), nullable=False, unique=True,
            comment="平台订单号",
        ),
        sa.Column(
            "meituan_order_id", sa.String(100), nullable=True,
            comment="美团侧订单ID",
        ),
        sa.Column(
            "total_amount", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="总金额",
        ),
        sa.Column(
            "cash_paid", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="现金支付",
        ),
        sa.Column(
            "balance_paid", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="余额支付",
        ),
        sa.Column(
            "reach_half", sa.Boolean(), nullable=False,
            server_default="0", comment="是否已达半额条件",
        ),
        sa.Column(
            "bonus_points", sa.Integer(), nullable=False,
            server_default="0", comment="获得积分",
        ),
        sa.Column(
            "status", sa.String(20), nullable=False,
            server_default="pending",
            comment="状态: pending/confirmed/completed/cancelled/refunded",
        ),
        sa.Column("detail", sa.Text(), nullable=True, comment="订单详情(JSON)"),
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
        comment="美团商旅订单表",
    )
    op.create_index("idx_mt_order_no", "meituan_orders", ["order_no"], unique=True)
    op.create_index("idx_mt_user_id", "meituan_orders", ["user_id"])
    op.create_index("idx_mt_biz_type", "meituan_orders", ["biz_type"])
    op.create_index(
        "idx_mt_user_status", "meituan_orders", ["user_id", "status"],
    )


def downgrade() -> None:
    """Drop meituan_orders table."""
    op.drop_table("meituan_orders")
