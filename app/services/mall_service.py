"""Mall (e-commerce) business logic — products, cart, orders."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.mall import CartItem, Category, MallOrder, OrderItem, Product
from app.services.asset_service import AssetService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_order_no() -> str:
    return f"ML{_utcnow().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"


class MallService:
    """Service layer for mall operations."""

    # ── Categories ──────────────────────────────────────────────────

    @staticmethod
    async def get_categories(db: AsyncSession) -> List[Dict[str, Any]]:
        """Get all product categories, sorted by sort_order."""
        result = await db.execute(
            select(Category).order_by(Category.sort_order, Category.id)
        )
        categories = result.scalars().all()
        return [
            {
                "id": c.id,
                "name": c.name,
                "icon": c.icon,
                "sort_order": c.sort_order,
            }
            for c in categories
        ]

    # ── Products ────────────────────────────────────────────────────

    @staticmethod
    async def get_products(
        db: AsyncSession,
        category_id: Optional[int] = None,
        keyword: Optional[str] = None,
        sort_by: str = "default",
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get paginated product list with optional filters."""
        conditions = [Product.status == "active"]

        if category_id is not None:
            conditions.append(Product.category_id == category_id)
        if keyword:
            conditions.append(Product.name.ilike(f"%{keyword}%"))

        query = select(Product).where(and_(*conditions))
        count_query = select(func.count(Product.id)).where(and_(*conditions))

        # Sorting
        if sort_by == "price_asc":
            query = query.order_by(Product.price.asc())
        elif sort_by == "price_desc":
            query = query.order_by(Product.price.desc())
        elif sort_by == "sales":
            query = query.order_by(Product.sales.desc())
        else:
            query = query.order_by(Product.id.desc())

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        query = query.offset((page - 1) * size).limit(size)
        result = await db.execute(query)
        products = result.scalars().all()

        return {
            "items": [
                MallService._product_to_dict(p) for p in products
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    @staticmethod
    async def get_product(
        db: AsyncSession, product_id: int
    ) -> Dict[str, Any]:
        """Get a single product by ID."""
        result = await db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise NotFoundException(message="商品不存在")
        return MallService._product_to_dict(product)

    @staticmethod
    def _product_to_dict(p: Product) -> Dict[str, Any]:
        return {
            "id": p.id,
            "category_id": p.category_id,
            "name": p.name,
            "description": p.description,
            "price": float(p.price),
            "stock": p.stock,
            "sales": p.sales,
            "image": p.image,
            "images": json.loads(p.images) if p.images else None,
            "status": p.status,
        }

    # ── Cart ────────────────────────────────────────────────────────

    @staticmethod
    async def get_cart(
        db: AsyncSession, user_id: int
    ) -> Dict[str, Any]:
        """Get the current user's shopping cart with product details."""
        result = await db.execute(
            select(CartItem).where(CartItem.user_id == user_id)
            .order_by(CartItem.create_time.desc())
        )
        items = result.scalars().all()

        cart_items = []
        total = Decimal("0")

        for item in items:
            product = await db.execute(
                select(Product).where(Product.id == item.product_id)
            )
            product = product.scalar_one_or_none()
            if not product or product.status != "active":
                continue

            sub_total = product.price * item.quantity
            total += sub_total
            cart_items.append({
                "id": item.id,
                "product_id": item.product_id,
                "product_name": product.name,
                "product_image": product.image,
                "price": float(product.price),
                "quantity": item.quantity,
                "sub_total": float(sub_total),
            })

        return {"items": cart_items, "total_amount": float(total)}

    @staticmethod
    async def add_to_cart(
        db: AsyncSession, user_id: int, product_id: int, quantity: int = 1
    ) -> Dict[str, Any]:
        """Add a product to the cart (or increase quantity if already present)."""
        # Verify product exists and is active
        result = await db.execute(
            select(Product).where(
                Product.id == product_id,
                Product.status == "active",
            )
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise NotFoundException(message="商品不存在或已下架")

        if product.stock < quantity:
            raise BadRequestException(
                message=f"库存不足: 当前库存{product.stock}, 需要{quantity}"
            )

        # Check if already in cart
        result = await db.execute(
            select(CartItem).where(
                CartItem.user_id == user_id,
                CartItem.product_id == product_id,
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            existing.quantity += quantity
            if existing.quantity > product.stock:
                raise BadRequestException(
                    message=f"购物车数量超过库存: 当前库存{product.stock}"
                )
        else:
            cart_item = CartItem(
                user_id=user_id,
                product_id=product_id,
                quantity=quantity,
            )
            db.add(cart_item)

        await db.flush()
        return await MallService.get_cart(db, user_id)

    @staticmethod
    async def update_cart_item(
        db: AsyncSession, user_id: int, product_id: int, quantity: int
    ) -> Dict[str, Any]:
        """Update cart item quantity (0 = remove)."""
        result = await db.execute(
            select(CartItem).where(
                CartItem.user_id == user_id,
                CartItem.product_id == product_id,
            )
        )
        cart_item = result.scalar_one_or_none()
        if cart_item is None:
            raise NotFoundException(message="购物车中无此商品")

        if quantity <= 0:
            await db.delete(cart_item)
        else:
            # Verify stock
            product_result = await db.execute(
                select(Product).where(Product.id == product_id)
            )
            product = product_result.scalar_one_or_none()
            if product and quantity > product.stock:
                raise BadRequestException(
                    message=f"库存不足: 当前库存{product.stock}"
                )
            cart_item.quantity = quantity

        await db.flush()
        return await MallService.get_cart(db, user_id)

    @staticmethod
    async def clear_cart(
        db: AsyncSession, user_id: int
    ) -> Dict[str, Any]:
        """Remove all items from the cart."""
        result = await db.execute(
            select(CartItem).where(CartItem.user_id == user_id)
        )
        items = result.scalars().all()
        for item in items:
            await db.delete(item)
        await db.flush()
        return {"items": [], "total_amount": 0.0}

    # ── Orders ──────────────────────────────────────────────────────

    @staticmethod
    async def checkout(
        db: AsyncSession,
        user_id: int,
        product_ids: Optional[List[int]] = None,
        remark: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create an order from cart items.

        Args:
            db: Database session.
            user_id: The ordering user.
            product_ids: Specific products to checkout (None = all).
            remark: Optional order remark.

        Returns:
            Dict with the created order details.

        Raises:
            BadRequestException: Cart empty or stock insufficient.
        """
        # Get cart items
        query = select(CartItem).where(CartItem.user_id == user_id)
        if product_ids:
            query = query.where(CartItem.product_id.in_(product_ids))
        result = await db.execute(query)
        cart_items = result.scalars().all()

        if not cart_items:
            raise BadRequestException(message="购物车为空，请先添加商品")

        # Build order items and validate stock
        order_items_data = []
        total_amount = Decimal("0")

        for cart_item in cart_items:
            product_result = await db.execute(
                select(Product).where(
                    Product.id == cart_item.product_id,
                    Product.status == "active",
                )
            )
            product = product_result.scalar_one_or_none()
            if not product:
                raise BadRequestException(
                    message=f"商品ID {cart_item.product_id} 已下架"
                )

            if product.stock < cart_item.quantity:
                raise BadRequestException(
                    message=f"商品\"{product.name}\"库存不足: "
                    f"当前{product.stock}, 需要{cart_item.quantity}"
                )

            sub_total = product.price * cart_item.quantity
            total_amount += sub_total

            order_items_data.append({
                "product_id": product.id,
                "product_name": product.name,
                "product_image": product.image,
                "price": product.price,
                "quantity": cart_item.quantity,
                "sub_total": sub_total,
            })

        # Create order and order items atomically
        order_no = _gen_order_no()

        async with db.begin():
            order = MallOrder(
                order_no=order_no,
                user_id=user_id,
                total_amount=total_amount,
                status="pending",
                remark=remark,
            )
            db.add(order)
            await db.flush()

            for item_data in order_items_data:
                order_item = OrderItem(
                    order_id=order.id,
                    **item_data,
                )
                db.add(order_item)

                # Deduct stock
                await db.execute(
                    Product.__table__.update()
                    .where(Product.id == item_data["product_id"])
                    .values(
                        stock=Product.stock - item_data["quantity"],
                        sales=Product.sales + item_data["quantity"],
                    )
                )

            # Remove checked-out items from cart
            for cart_item in cart_items:
                await db.delete(cart_item)

        await db.refresh(order)
        return await MallService._get_order_with_items(db, order)

    @staticmethod
    async def pay_order(
        db: AsyncSession, user_id: int, order_no: str
    ) -> Dict[str, Any]:
        """Pay for an order using user's balance.

        Deducts from user's balance (余额).

        Args:
            db: Database session.
            user_id: The order owner.
            order_no: Order number.

        Returns:
            Dict with updated order info.
        """
        result = await db.execute(
            select(MallOrder).where(
                MallOrder.order_no == order_no,
                MallOrder.user_id == user_id,
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundException(message="订单不存在")

        if order.status != "pending":
            raise BadRequestException(message=f"当前订单状态无法支付: {order.status}")

        async with db.begin():
            # Deduct balance
            await AssetService._sub_asset(
                db, user_id, "balance", order.total_amount,
                operation_type="mall_payment",
                reference_id=order_no,
                note=f"商城订单 {order_no} 支付 {order.total_amount} 元",
            )
            order.status = "paid"
            order.paid_at = _utcnow()
            order.paid_amount = order.total_amount

        await db.refresh(order)
        return await MallService._get_order_with_items(db, order)

    @staticmethod
    async def cancel_order(
        db: AsyncSession, user_id: int, order_no: str
    ) -> Dict[str, Any]:
        """Cancel an unpaid order and restore stock."""
        result = await db.execute(
            select(MallOrder).where(
                MallOrder.order_no == order_no,
                MallOrder.user_id == user_id,
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundException(message="订单不存在")

        if order.status not in ("pending", "paid"):
            raise BadRequestException(
                message=f"当前订单状态无法取消: {order.status}"
            )

        async with db.begin():
            # Restore stock for order items
            items_result = await db.execute(
                select(OrderItem).where(OrderItem.order_id == order.id)
            )
            order_items = items_result.scalars().all()

            for item in order_items:
                await db.execute(
                    Product.__table__.update()
                    .where(Product.id == item.product_id)
                    .values(
                        stock=Product.stock + item.quantity,
                        sales=Product.sales - item.quantity,
                    )
                )

            # Refund balance if paid
            if order.status == "paid" and order.paid_amount:
                await AssetService._add_asset(
                    db, user_id, "balance", order.paid_amount,
                    operation_type="mall_refund",
                    reference_id=order_no,
                    note=f"商城订单 {order_no} 取消退款 {order.paid_amount} 元",
                )

            order.status = "cancelled"

        await db.refresh(order)
        return await MallService._get_order_with_items(db, order)

    @staticmethod
    async def get_orders(
        db: AsyncSession,
        user_id: int,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get paginated orders for a user."""
        conditions = [MallOrder.user_id == user_id]
        if status:
            conditions.append(MallOrder.status == status)

        query = (
            select(MallOrder)
            .where(and_(*conditions))
            .order_by(desc(MallOrder.create_time))
            .offset((page - 1) * size)
            .limit(size)
        )
        count_query = select(func.count(MallOrder.id)).where(and_(*conditions))

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        result = await db.execute(query)
        orders = result.scalars().all()

        items = []
        for order in orders:
            items.append(await MallService._get_order_with_items(db, order))

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    @staticmethod
    async def get_order(
        db: AsyncSession, user_id: int, order_no: str
    ) -> Dict[str, Any]:
        """Get a single order by order number."""
        result = await db.execute(
            select(MallOrder).where(
                MallOrder.order_no == order_no,
                MallOrder.user_id == user_id,
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundException(message="订单不存在")
        return await MallService._get_order_with_items(db, order)

    @staticmethod
    async def _get_order_with_items(
        db: AsyncSession, order: MallOrder
    ) -> Dict[str, Any]:
        """Helper to build order dict with items."""
        items_result = await db.execute(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        items = items_result.scalars().all()

        return {
            "id": order.id,
            "order_no": order.order_no,
            "user_id": order.user_id,
            "total_amount": float(order.total_amount),
            "status": order.status,
            "paid_at": order.paid_at.isoformat() if order.paid_at else None,
            "paid_amount": float(order.paid_amount) if order.paid_amount else None,
            "remark": order.remark,
            "items": [
                {
                    "id": item.id,
                    "product_id": item.product_id,
                    "product_name": item.product_name,
                    "product_image": item.product_image,
                    "price": float(item.price),
                    "quantity": item.quantity,
                    "sub_total": float(item.sub_total),
                }
                for item in items
            ],
            "create_time": order.create_time.isoformat() if order.create_time else None,
            "update_time": order.update_time.isoformat() if order.update_time else None,
        }
