"""Payment business logic — hybrid pay, platform callbacks."""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.payment import PaymentOrder
from app.models.user import User
from app.services.asset_service import AssetService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Mock signing key — in production, load from settings/certs
_SIGN_KEY = "quanshui-pay-sign-key-2026"


def _generate_sign(payload: Dict[str, Any], secret: str = _SIGN_KEY) -> str:
    """Generate HMAC-SHA256 signature for a payload."""
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hmac.new(
        secret.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def _verify_sign(
    payload: Dict[str, Any], signature: str, secret: str = _SIGN_KEY
) -> bool:
    """Verify HMAC-SHA256 signature."""
    expected = _generate_sign(payload, secret)
    return hmac.compare_digest(expected, signature)


class PaymentService:
    """Service layer for payment operations."""

    CASH_RATIO_MIN = Decimal("0.50")  # Cash must cover at least 50% of total

    # ── Hybrid Pay ──────────────────────────────────────────────────

    @staticmethod
    async def hybrid_pay(
        db: AsyncSession,
        user_id: int,
        order_id: str,
        total: Decimal,
        cash_amount: Decimal,
        balance_amount: Decimal,
        channel: str,
    ) -> Dict[str, Any]:
        """Execute a hybrid payment (cash + balance).

        Rules:
        - Cash amount must be ≥ 50% of total (unless pure balance).
        - First deduct from user's balance (余额).
        - If balance is insufficient, auto-increase cash to cover.
        - If balance covers entire amount (no cash), mark paid immediately.
        - Otherwise create a pending payment order.

        Args:
            db: Database session.
            user_id: The paying user.
            order_id: Business order number.
            total: Total payment amount.
            cash_amount: Amount paid via cash channel.
            balance_amount: Amount paid via balance.
            channel: alipay or wechat.

        Returns:
            Dict with payment result.
        """
        if total <= 0:
            raise BadRequestException(message="无效的支付金额")

        # Rule: cash must be ≥ 50% of total (unless pure balance)
        if balance_amount == total:
            # Pure balance payment — no cash channel needed
            pass
        elif cash_amount < total * PaymentService.CASH_RATIO_MIN:
            raise BadRequestException(
                message=f"现金支付比例不能低于50%（当前现金: {cash_amount}, 总金额: {total}）"
            )

        # Deduct balance first
        if balance_amount > 0:
            assets = await AssetService.get_assets(db, user_id)
            actual_balance = assets.balance

            if actual_balance < balance_amount:
                # Insufficient balance — increase cash to cover deficit
                deficit = balance_amount - actual_balance
                cash_amount += deficit
                balance_amount = actual_balance

                # Recheck cash ratio
                if balance_amount < total:
                    if cash_amount < total * PaymentService.CASH_RATIO_MIN:
                        raise BadRequestException(
                            message=f"余额不足且调整后现金比例低于50%，请充值余额或使用更多现金支付"
                        )

        # Create payment order
        payment = PaymentOrder(
            order_id=order_id,
            user_id=user_id,
            total_amount=total,
            cash_amount=cash_amount,
            balance_amount=balance_amount,
            cash_channel=channel if cash_amount > 0 else None,
            status="pending",
        )
        db.add(payment)
        await db.flush()

        # If pure balance — complete immediately
        if cash_amount == 0 and balance_amount > 0:
            async with db.begin():
                # Deduct balance
                await AssetService._sub_asset(
                    db, user_id, "balance", balance_amount,
                    operation_type="payment",
                    reference_id=order_id,
                    note=f"支付订单 {order_id} 使用余额 {balance_amount} 元",
                )
                payment.status = "paid"
                payment.paid_at = _utcnow()
            await db.refresh(payment)
            return {
                "order_id": payment.order_id,
                "total_amount": float(payment.total_amount),
                "cash_amount": 0.0,
                "balance_amount": float(payment.balance_amount),
                "channel": None,
                "status": "paid",
                "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
                "message": "余额支付成功",
            }

        # Hybrid payment — deduct balance now, cash part will be handled by callback
        if balance_amount > 0:
            await AssetService._sub_asset(
                db, user_id, "balance", balance_amount,
                operation_type="payment",
                reference_id=order_id,
                note=f"支付订单 {order_id} 使用余额 {balance_amount} 元",
            )

        # Return payment info for downstream cash channel processing
        return {
            "order_id": payment.order_id,
            "total_amount": float(payment.total_amount),
            "cash_amount": float(payment.cash_amount),
            "balance_amount": float(payment.balance_amount),
            "channel": channel,
            "status": "pending",
            "paid_at": None,
            "message": f"请完成{channel}支付",
        }

    # ── Callbacks ──────────────────────────────────────────────────

    @staticmethod
    async def handle_alipay_callback(
        db: AsyncSession, callback_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle Alipay payment callback (async notification).

        Verifies the signature, updates the payment order status.

        Args:
            db: Database session.
            callback_data: Alipay callback payload.

        Returns:
            Dict with response for Alipay.
        """
        return await PaymentService._handle_channel_callback(
            db, callback_data, "alipay"
        )

    @staticmethod
    async def handle_wechat_callback(
        db: AsyncSession, callback_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle WeChat payment callback.

        Verifies the signature, updates the payment order status.

        Args:
            db: Database session.
            callback_data: WeChat callback payload.

        Returns:
            Dict with response for WeChat.
        """
        return await PaymentService._handle_channel_callback(
            db, callback_data, "wechat"
        )

    @staticmethod
    async def _handle_channel_callback(
        db: AsyncSession,
        callback_data: Dict[str, Any],
        channel: str,
    ) -> Dict[str, Any]:
        """Generic callback handler for payment channels.

        Expected callback_data format:
        {
            "order_id": "...",      # Our order ID
            "trade_no": "...",      # Channel transaction number
            "total_amount": "...",  # String or number
            "status": "success",    # success/fail
            "sign": "..."           # HMAC signature
        }
        """
        order_id = callback_data.get("order_id", "")
        trade_no = callback_data.get("trade_no", "")
        channel_status = callback_data.get("status", "")
        sign = callback_data.get("sign", "")

        if not order_id or not sign:
            raise BadRequestException(message="回调参数不完整")

        # Verify signature (skip sign field for signing)
        verify_payload = {
            k: v for k, v in callback_data.items() if k != "sign"
        }
        if not _verify_sign(verify_payload, sign):
            raise BadRequestException(message="签名验证失败")

        # Find payment order
        result = await db.execute(
            select(PaymentOrder).where(PaymentOrder.order_id == order_id)
        )
        payment = result.scalar_one_or_none()
        if payment is None:
            raise NotFoundException(message="支付订单不存在")

        if payment.status == "paid":
            return {"code": 0, "message": "success", "data": {"status": "already_paid"}}

        if payment.cash_channel != channel:
            raise BadRequestException(
                message=f"支付渠道不匹配: 期望{payment.cash_channel}, 收到{channel}"
            )

        if channel_status == "success":
            payment.status = "paid"
            payment.paid_at = _utcnow()
            await db.flush()
            return {
                "code": 0,
                "message": "success",
                "data": {
                    "order_id": order_id,
                    "trade_no": trade_no,
                    "status": "paid",
                },
            }
        else:
            # Payment failed — refund balance if any was deducted
            if payment.balance_amount > 0:
                await AssetService._add_asset(
                    db, payment.user_id, "balance", payment.balance_amount,
                    operation_type="payment_refund",
                    reference_id=order_id,
                    note=f"支付失败退款 {payment.balance_amount} 元",
                )
            payment.status = "failed"
            await db.flush()
            return {
                "code": 0,
                "message": "success",
                "data": {
                    "order_id": order_id,
                    "trade_no": trade_no,
                    "status": "failed",
                },
            }

    # ── Order Queries ───────────────────────────────────────────────

    @staticmethod
    async def get_orders(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get paginated payment orders for a user."""
        query = (
            select(PaymentOrder)
            .where(PaymentOrder.user_id == user_id)
            .order_by(desc(PaymentOrder.create_time))
            .offset((page - 1) * size)
            .limit(size)
        )
        count_query = select(func.count(PaymentOrder.id)).where(
            PaymentOrder.user_id == user_id
        )

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        result = await db.execute(query)
        orders = result.scalars().all()

        return {
            "items": [
                {
                    "id": order.id,
                    "order_id": order.order_id,
                    "user_id": order.user_id,
                    "total_amount": float(order.total_amount),
                    "cash_amount": float(order.cash_amount),
                    "balance_amount": float(order.balance_amount),
                    "cash_channel": order.cash_channel,
                    "status": order.status,
                    "paid_at": (
                        order.paid_at.isoformat() if order.paid_at else None
                    ),
                    "create_time": (
                        order.create_time.isoformat()
                        if order.create_time else None
                    ),
                    "update_time": (
                        order.update_time.isoformat()
                        if order.update_time else None
                    ),
                }
                for order in orders
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }
