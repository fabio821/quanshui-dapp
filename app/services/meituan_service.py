"""Meituan business travel service — MCP search + order management."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.meituan import MeituanOrder
from app.models.user import User
from app.services.asset_service import AssetService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_order_no() -> str:
    return f"MT{_utcnow().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:8].upper()}"


# ── Mock search results (fallback when MCP is unavailable) ──────────

_MOCK_HOTELS = [
    {"id": "ht001", "name": "全季酒店(北京西站店)", "price": 399.0, "rating": 4.5, "address": "北京市丰台区广安路1号", "image": "https://picsum.photos/seed/hotel1/400/300"},
    {"id": "ht002", "name": "汉庭酒店(上海南京路店)", "price": 299.0, "rating": 4.2, "address": "上海市黄浦区南京东路100号", "image": "https://picsum.photos/seed/hotel2/400/300"},
    {"id": "ht003", "name": "如家酒店(深圳华强北店)", "price": 259.0, "rating": 4.0, "address": "深圳市福田区华强北路88号", "image": "https://picsum.photos/seed/hotel3/400/300"},
]

_MOCK_HOTEL_DETAIL = {
    "ht001": {"id": "ht001", "name": "全季酒店(北京西站店)", "price": 399.0, "rating": 4.5, "address": "北京市丰台区广安路1号", "image": "https://picsum.photos/seed/hotel1/400/300", "phone": "010-88886666", "rooms": [{"type": "大床房", "price": 399}, {"type": "标准间", "price": 459}]},
    "ht002": {"id": "ht002", "name": "汉庭酒店(上海南京路店)", "price": 299.0, "rating": 4.2, "address": "上海市黄浦区南京东路100号", "image": "https://picsum.photos/seed/hotel2/400/300", "phone": "021-68886666", "rooms": [{"type": "大床房", "price": 299}, {"type": "双床房", "price": 349}]},
    "ht003": {"id": "ht003", "name": "如家酒店(深圳华强北店)", "price": 259.0, "rating": 4.0, "address": "深圳市福田区华强北路88号", "image": "https://picsum.photos/seed/hotel3/400/300", "phone": "0755-88886666", "rooms": [{"type": "大床房", "price": 259}]},
}

_MOCK_FOOD = [
    {"id": "fd001", "name": "海底捞(王府井店)", "price": 150.0, "rating": 4.8, "description": "火锅", "image": "https://picsum.photos/seed/food1/400/300"},
    {"id": "fd002", "name": "西贝莜面村(朝阳大悦城店)", "price": 120.0, "rating": 4.5, "description": "西北菜", "image": "https://picsum.photos/seed/food2/400/300"},
    {"id": "fd003", "name": "外婆家(西湖银泰店)", "price": 85.0, "rating": 4.3, "description": "杭帮菜", "image": "https://picsum.photos/seed/food3/400/300"},
]

_MOCK_FLIGHTS = [
    {"id": "fl001", "name": "CA123 北京→上海", "price": 1200.0, "description": "07:00-09:00 首都T3→浦东T2", "extra": {"airline": "中国国航", "departure": "北京首都", "arrival": "上海浦东", "dep_time": "07:00", "arr_time": "09:00"}},
    {"id": "fl002", "name": "MU456 上海→深圳", "price": 980.0, "description": "10:00-12:30 浦东T1→宝安T3", "extra": {"airline": "东方航空", "departure": "上海浦东", "arrival": "深圳宝安", "dep_time": "10:00", "arr_time": "12:30"}},
    {"id": "fl003", "name": "CZ789 广州→北京", "price": 1100.0, "description": "14:00-17:00 白云T2→首都T3", "extra": {"airline": "南方航空", "departure": "广州白云", "arrival": "北京首都", "dep_time": "14:00", "arr_time": "17:00"}},
]

_MOCK_TRAINS = [
    {"id": "tr001", "name": "G101 北京→上海", "price": 553.0, "description": "06:30-12:30 北京南→上海虹桥", "extra": {"type": "高铁", "departure": "北京南", "arrival": "上海虹桥", "dep_time": "06:30", "arr_time": "12:30", "duration": "6h"}},
    {"id": "tr002", "name": "D321 上海→杭州", "price": 117.0, "description": "08:00-10:00 上海虹桥→杭州东", "extra": {"type": "动车", "departure": "上海虹桥", "arrival": "杭州东", "dep_time": "08:00", "arr_time": "10:00", "duration": "2h"}},
    {"id": "tr003", "name": "G79 深圳→广州", "price": 99.0, "description": "07:30-08:50 深圳北→广州南", "extra": {"type": "高铁", "departure": "深圳北", "arrival": "广州南", "dep_time": "07:30", "arr_time": "08:50", "duration": "1h20m"}},
]


class MeituanService:
    """Service layer for Meituan business travel operations."""

    # ── Search via MCP (with mock fallback) ─────────────────────────

    @staticmethod
    async def search_hotels(
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Search hotels via Meituan MCP.

        In production, calls meituan_search_hotels MCP tool.
        Currently returns mock data.
        """
        # TODO: Replace with actual MCP call:
        #   result = await mcp_call("meituan_search_hotels", keyword=keyword, ...)
        items = _MOCK_HOTELS
        if keyword:
            items = [i for i in items if keyword.lower() in i["name"].lower()]
        return {"items": items, "total": len(items)}

    @staticmethod
    async def get_hotel_detail(hotel_id: str) -> Dict[str, Any]:
        """Get hotel detail by ID."""
        # TODO: Replace with actual MCP call
        detail = _MOCK_HOTEL_DETAIL.get(hotel_id)
        if not detail:
            raise NotFoundException(message="酒店不存在")
        return detail

    @staticmethod
    async def search_food(
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Search restaurants/food via Meituan MCP."""
        items = _MOCK_FOOD
        if keyword:
            items = [i for i in items if keyword.lower() in i["name"].lower()
                     or keyword.lower() in (i.get("description", "") or "").lower()]
        return {"items": items, "total": len(items)}

    @staticmethod
    async def search_flights(
        departure: Optional[str] = None,
        arrival: Optional[str] = None,
        date: Optional[str] = None,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Search flights via Meituan MCP."""
        items = _MOCK_FLIGHTS
        return {"items": items, "total": len(items)}

    @staticmethod
    async def search_trains(
        departure: Optional[str] = None,
        arrival: Optional[str] = None,
        date: Optional[str] = None,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Search trains via Meituan MCP."""
        items = _MOCK_TRAINS
        return {"items": items, "total": len(items)}

    # ── Order Management (Local) ────────────────────────────────────

    @staticmethod
    async def create_order(
        db: AsyncSession,
        user_id: int,
        biz_type: str,
        product_id: str,
        product_name: str,
        total_amount: Decimal,
        cash_paid: Decimal,
        balance_paid: Decimal,
        detail: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create a Meituan order.

        Deducts balance if balance_paid > 0, and creates the order
        record with a generated order number.

        Args:
            db: Database session.
            user_id: The ordering user.
            biz_type: hotel/food/flight/train.
            product_id: Meituan product/service ID.
            product_name: Product name.
            total_amount: Total order amount.
            cash_paid: Cash payment amount.
            balance_paid: Balance payment amount.
            detail: Optional order details.

        Returns:
            Dict with created order info.
        """
        if total_amount <= 0:
            raise BadRequestException(message="无效的订单金额")

        if cash_paid + balance_paid != total_amount:
            raise BadRequestException(message="支付金额之和不等于总金额")

        order_no = _gen_order_no()
        reach_half = cash_paid >= total_amount * Decimal("0.5")
        bonus_points = int(total_amount)  # 1 point per yuan

        # Deduct balance if applicable
        if balance_paid > 0:
            await AssetService._sub_asset(
                db, user_id, "balance", balance_paid,
                operation_type="meituan_payment",
                reference_id=order_no,
                note=f"美团{biz_type}订单 {product_name} 使用余额 {balance_paid} 元",
            )

        order = MeituanOrder(
            user_id=user_id,
            biz_type=biz_type,
            order_no=order_no,
            total_amount=total_amount,
            cash_paid=cash_paid,
            balance_paid=balance_paid,
            reach_half=reach_half,
            bonus_points=bonus_points,
            status="confirmed",
            detail=json.dumps(detail, ensure_ascii=False) if detail else None,
        )
        db.add(order)
        await db.flush()
        await db.refresh(order)

        return {
            "id": order.id,
            "user_id": order.user_id,
            "biz_type": order.biz_type,
            "order_no": order.order_no,
            "meituan_order_id": order.meituan_order_id,
            "total_amount": float(order.total_amount),
            "cash_paid": float(order.cash_paid),
            "balance_paid": float(order.balance_paid),
            "reach_half": order.reach_half,
            "bonus_points": order.bonus_points,
            "status": order.status,
            "detail": detail,
            "create_time": order.create_time.isoformat() if order.create_time else None,
            "update_time": order.update_time.isoformat() if order.update_time else None,
        }

    @staticmethod
    async def cancel_order(
        db: AsyncSession,
        user_id: int,
        order_no: str,
    ) -> Dict[str, Any]:
        """Cancel a Meituan order.

        Refunds balance if any was paid. Changes status to cancelled.

        Args:
            db: Database session.
            user_id: The order owner.
            order_no: The platform order number.

        Returns:
            Dict with updated order info.
        """
        result = await db.execute(
            select(MeituanOrder).where(
                MeituanOrder.order_no == order_no,
                MeituanOrder.user_id == user_id,
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundException(message="订单不存在")

        if order.status in ("cancelled", "refunded"):
            raise BadRequestException(message="该订单已取消或已退款")

        if order.status == "completed":
            raise BadRequestException(message="已完成订单无法取消")

        async with db.begin():
            # Refund balance
            if order.balance_paid > 0:
                await AssetService._add_asset(
                    db, user_id, "balance", order.balance_paid,
                    operation_type="meituan_refund",
                    reference_id=order_no,
                    note=f"美团{order.biz_type}订单取消退款 {order.balance_paid} 元",
                )
            order.status = "cancelled"

        await db.refresh(order)
        return {
            "id": order.id,
            "order_no": order.order_no,
            "status": order.status,
            "balance_refunded": float(order.balance_paid),
        }

    @staticmethod
    async def get_order(
        db: AsyncSession,
        user_id: int,
        order_no: str,
    ) -> Dict[str, Any]:
        """Get a single Meituan order by order number."""
        result = await db.execute(
            select(MeituanOrder).where(
                MeituanOrder.order_no == order_no,
                MeituanOrder.user_id == user_id,
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundException(message="订单不存在")

        return {
            "id": order.id,
            "user_id": order.user_id,
            "biz_type": order.biz_type,
            "order_no": order.order_no,
            "meituan_order_id": order.meituan_order_id,
            "total_amount": float(order.total_amount),
            "cash_paid": float(order.cash_paid),
            "balance_paid": float(order.balance_paid),
            "reach_half": order.reach_half,
            "bonus_points": order.bonus_points,
            "status": order.status,
            "detail": json.loads(order.detail) if order.detail else None,
            "create_time": order.create_time.isoformat() if order.create_time else None,
            "update_time": order.update_time.isoformat() if order.update_time else None,
        }
