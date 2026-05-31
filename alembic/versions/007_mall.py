"""Create mall tables: categories, products, cart, orders, order_items.

Revision ID: 007
Revises: 006
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all mall tables."""

    # --- Categories ---
    op.create_table(
        "mall_categories",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(50), nullable=False, unique=True, comment="分类名称"),
        sa.Column("icon", sa.String(200), nullable=True, comment="分类图标URL"),
        sa.Column("sort_order", sa.SmallInteger(), nullable=False,
                  server_default="0", comment="排序序号"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="商品分类表",
    )

    # --- Products ---
    op.create_table(
        "mall_products",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("category_id", sa.BigInteger(), nullable=False, comment="分类ID"),
        sa.Column("name", sa.String(200), nullable=False, comment="商品名称"),
        sa.Column("description", sa.Text(), nullable=True, comment="商品描述"),
        sa.Column("price", sa.DECIMAL(12, 2), nullable=False, comment="价格(元)"),
        sa.Column("stock", sa.Integer(), nullable=False,
                  server_default="0", comment="库存"),
        sa.Column("sales", sa.Integer(), nullable=False,
                  server_default="0", comment="已售数量"),
        sa.Column("image", sa.String(500), nullable=True, comment="商品图片URL"),
        sa.Column("images", sa.Text(), nullable=True, comment="商品多图(JSON数组)"),
        sa.Column("status", sa.String(20), nullable=False,
                  server_default="active", comment="状态: active/inactive/deleted"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="商品表",
    )
    op.create_index("idx_mall_prod_cat", "mall_products", ["category_id"])
    op.create_index("idx_mall_prod_status", "mall_products", ["status"])

    # --- Cart ---
    op.create_table(
        "mall_cart",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column("product_id", sa.BigInteger(), nullable=False, comment="商品ID"),
        sa.Column("quantity", sa.Integer(), nullable=False,
                  server_default="1", comment="数量"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="购物车表",
    )
    op.create_index("idx_cart_user", "mall_cart", ["user_id"])
    op.create_index("idx_cart_user_prod", "mall_cart", ["user_id", "product_id"])

    # --- Orders ---
    op.create_table(
        "mall_orders",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("order_no", sa.String(64), nullable=False, unique=True, comment="订单号"),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column("total_amount", sa.DECIMAL(12, 2), nullable=False, comment="订单总金额"),
        sa.Column("status", sa.String(20), nullable=False,
                  server_default="pending",
                  comment="状态: pending/paid/shipped/delivered/completed/cancelled"),
        sa.Column("paid_at", sa.DateTime(), nullable=True, comment="支付时间"),
        sa.Column("paid_amount", sa.DECIMAL(12, 2), nullable=True, comment="实际支付金额"),
        sa.Column("remark", sa.String(500), nullable=True, comment="订单备注"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.Column("update_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="商城订单表",
    )
    op.create_index("idx_mall_order_no", "mall_orders", ["order_no"], unique=True)
    op.create_index("idx_mall_order_user", "mall_orders", ["user_id"])
    op.create_index("idx_mall_order_status", "mall_orders", ["status"])

    # --- Order Items ---
    op.create_table(
        "mall_order_items",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.BigInteger(), nullable=False, comment="订单ID"),
        sa.Column("product_id", sa.BigInteger(), nullable=False, comment="商品ID"),
        sa.Column("product_name", sa.String(200), nullable=False, comment="商品名称(快照)"),
        sa.Column("product_image", sa.String(500), nullable=True, comment="商品图片(快照)"),
        sa.Column("price", sa.DECIMAL(12, 2), nullable=False, comment="购买时单价"),
        sa.Column("quantity", sa.Integer(), nullable=False, comment="购买数量"),
        sa.Column("sub_total", sa.DECIMAL(12, 2), nullable=False, comment="小计金额"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="订单商品项表",
    )
    op.create_index("idx_mall_oi_order", "mall_order_items", ["order_id"])
    op.create_index("idx_mall_oi_product", "mall_order_items", ["product_id"])


def downgrade() -> None:
    """Drop all mall tables."""
    op.drop_table("mall_order_items")
    op.drop_table("mall_orders")
    op.drop_table("mall_cart")
    op.drop_table("mall_products")
    op.drop_table("mall_categories")
