"""SQLAlchemy ORM models for mall (e-commerce) module."""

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


class Category(Base):
    """Product category."""

    __tablename__ = "mall_categories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="分类名称"
    )
    icon: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="分类图标URL"
    )
    sort_order: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0, server_default="0",
        comment="排序序号",
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return f"<Category(id={self.id}, name={self.name})>"


class Product(Base):
    """Mall product."""

    __tablename__ = "mall_products"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="分类ID"
    )
    name: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="商品名称"
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="商品描述"
    )
    price: Mapped[Decimal] = mapped_column(
        DECIMAL(12, 2), nullable=False, comment="价格(元)"
    )
    stock: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="库存"
    )
    sales: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="已售数量"
    )
    image: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="商品图片URL"
    )
    images: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="商品多图(JSON数组)"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active",
        comment="状态: active/inactive/deleted",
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
        return f"<Product(id={self.id}, name={self.name}, price={self.price})>"


class CartItem(Base):
    """Shopping cart item."""

    __tablename__ = "mall_cart"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    product_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, comment="商品ID"
    )
    quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1", comment="数量"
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
            f"<CartItem(user_id={self.user_id}, product_id={self.product_id}, "
            f"qty={self.quantity})>"
        )


class MallOrder(Base):
    """Mall order."""

    __tablename__ = "mall_orders"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True, comment="订单号"
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    total_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(12, 2), nullable=False, comment="订单总金额"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending",
        comment="状态: pending/paid/shipped/delivered/completed/cancelled",
    )
    paid_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="支付时间"
    )
    paid_amount: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(12, 2), nullable=True, comment="实际支付金额"
    )
    remark: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="订单备注"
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
            f"<MallOrder(order_no={self.order_no}, user_id={self.user_id}, "
            f"total={self.total_amount}, status={self.status})>"
        )


class OrderItem(Base):
    """Individual item within a mall order."""

    __tablename__ = "mall_order_items"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="订单ID"
    )
    product_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, comment="商品ID"
    )
    product_name: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="商品名称(快照)"
    )
    product_image: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="商品图片(快照)"
    )
    price: Mapped[Decimal] = mapped_column(
        DECIMAL(12, 2), nullable=False, comment="购买时单价"
    )
    quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="购买数量"
    )
    sub_total: Mapped[Decimal] = mapped_column(
        DECIMAL(12, 2), nullable=False, comment="小计金额"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<OrderItem(order_id={self.order_id}, product={self.product_name}, "
            f"qty={self.quantity}, subtotal={self.sub_total})>"
        )
