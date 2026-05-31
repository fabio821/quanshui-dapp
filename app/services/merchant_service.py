"""Merchant settlement services — instant settle, balance account, withdraw, shopping settlement."""

from __future__ import annotations

import random
import string
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select, func as sa_func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import BadRequestException, NotFoundException, AppException
from app.models.merchant import (
    Merchant,
    MerchantBalance,
    MerchantBalanceRecord,
    MerchantWithdrawRequest,
    SettlementOrder,
)
from app.services.asset_service import AssetService


class MerchantService:
    """合作商管理与结算服务."""

    @staticmethod
    def _generate_order_no(biz_type: str = "SP") -> str:
        """Generate settlement order number."""
        date_part = datetime.now().strftime("%Y%m%d")
        rand_part = "".join(random.choices(string.digits, k=6))
        return f"{biz_type}{date_part}{rand_part}"

    # ========== Merchant CRUD ==========

    @staticmethod
    async def get_merchant(db: AsyncSession, merchant_id: int) -> Merchant:
        """Get merchant by ID."""
        result = await db.execute(select(Merchant).where(Merchant.id == merchant_id))
        merchant = result.scalar_one_or_none()
        if not merchant:
            raise NotFoundException(f"商户不存在 (id={merchant_id})")
        return merchant

    @staticmethod
    async def get_merchant_balance(db: AsyncSession, merchant_id: int) -> MerchantBalance:
        """Get or create merchant balance account."""
        result = await db.execute(
            select(MerchantBalance).where(MerchantBalance.merchant_id == merchant_id)
        )
        balance = result.scalar_one_or_none()
        if not balance:
            balance = MerchantBalance(merchant_id=merchant_id)
            db.add(balance)
            await db.flush()
        return balance

    @staticmethod
    async def create_settlement_order(
        db: AsyncSession,
        merchant_id: int,
        user_id: int,
        biz_type: str,
        total_amount: Decimal,
        balance_amount: Decimal,
        merchant_share: Decimal,
        platform_fee: Decimal,
        settle_mode: int,
    ) -> SettlementOrder:
        """Create a new settlement order."""
        order = SettlementOrder(
            order_no=MerchantService._generate_order_no(),
            merchant_id=merchant_id,
            user_id=user_id,
            biz_type=biz_type,
            total_amount=total_amount,
            balance_amount=balance_amount,
            merchant_share=merchant_share,
            platform_fee=platform_fee,
            settle_mode=settle_mode,
            status=0,
        )
        db.add(order)
        await db.flush()
        return order

    # ========== 余额消费 - 即时到账（微信分账） ==========

    @staticmethod
    async def balance_pay_instant_settle(
        db: AsyncSession,
        order_id: int,
        merchant: Merchant,
        balance_amount: Decimal,
        platform_fee: Decimal,
        merchant_share: Decimal,
    ) -> Dict[str, Any]:
        """
        余额消费 - 即时到账模式 (模式1)
        
        用户余额支付后，即时调用微信分账API到合作商微信商户号。
        注意：此处为模拟实现，生产环境需接入真实微信分账API。
        """
        order = await db.execute(
            select(SettlementOrder).where(SettlementOrder.id == order_id)
        )
        order = order.scalar_one_or_none()
        if not order:
            raise NotFoundException("结算订单不存在")

        # 微信分账（模拟）
        # 生产环境: 调用 WeChat Profit Sharing API
        sharing_no = f"SHARE{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}"
        
        # 更新订单状态
        order.status = 3  # 已分账
        order.settle_type = "instant"
        order.settle_time = datetime.now(timezone.utc).replace(tzinfo=None)
        order.paid_at = order.settle_time
        order.sharing_no = sharing_no
        await db.flush()

        return {
            "status": "completed",
            "settle_type": "instant",
            "sharing_no": sharing_no,
            "merchant_share": merchant_share,
            "platform_fee": platform_fee,
        }

    # ========== 余额消费 - 到账提现模式 ==========

    @staticmethod
    async def balance_pay_to_merchant_account(
        db: AsyncSession,
        order_id: int,
        merchant: Merchant,
        balance_amount: Decimal,
    ) -> Dict[str, Any]:
        """
        余额消费 - 到账提现模式 (模式2)
        
        用户余额支付后，资金进入合作商泉水内部余额，等待提现。
        """
        order_result = await db.execute(
            select(SettlementOrder).where(SettlementOrder.id == order_id)
        )
        order = order_result.scalar_one_or_none()
        if not order:
            raise NotFoundException("结算订单不存在")

        # 增加合作商内部余额
        merchant_balance = await MerchantService.get_merchant_balance(db, merchant.id)
        merchant_balance.balance += balance_amount
        merchant_balance.withdrawable += balance_amount

        # 记录余额到账
        record = MerchantBalanceRecord(
            merchant_id=merchant.id,
            order_id=order.id,
            amount=balance_amount,
            source_type=1,  # 余额消费到账
            status=1,  # 已入账
            settle_time=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(record)

        # 更新订单状态
        order.status = 3  # 已结算
        order.settle_type = "account_balance"
        order.settle_time = datetime.now(timezone.utc).replace(tzinfo=None)
        order.paid_at = order.settle_time
        await db.flush()

        return {
            "status": "completed",
            "settle_type": "account_balance",
        }

    # ========== 购物收货周期结算 ==========

    @staticmethod
    async def confirm_receipt_and_settle(
        db: AsyncSession,
        order_no: str,
    ) -> Dict[str, Any]:
        """
        确认收货并触发余额结算（适用于购物订单）。
        
        用户使用余额购买实物商品，确认收货后资金进入合作商内部余额。
        """
        result = await db.execute(
            select(SettlementOrder).where(SettlementOrder.order_no == order_no)
        )
        order = result.scalar_one_or_none()
        if not order:
            raise NotFoundException(f"结算订单不存在 (order_no={order_no})")

        if order.status != 1:
            raise BadRequestException("订单状态不可确认收货")

        # 更新订单状态为"已确认收货"
        order.status = 2
        order.confirm_time = datetime.now(timezone.utc).replace(tzinfo=None)
        await db.flush()

        # 触发余额结算（到合作商内部余额）
        if order.balance_amount > 0:
            merchant = await MerchantService.get_merchant(db, order.merchant_id)
            merchant_balance = await MerchantService.get_merchant_balance(db, merchant.id)
            merchant_balance.balance += order.balance_amount
            merchant_balance.withdrawable += order.balance_amount

            # 记录余额到账
            record = MerchantBalanceRecord(
                merchant_id=merchant.id,
                order_id=order.id,
                amount=order.balance_amount,
                source_type=2,  # 周期结算到账
                status=1,
                settle_time=datetime.now(timezone.utc).replace(tzinfo=None),
            )
            db.add(record)

            # 更新订单状态
            order.status = 4  # 已完成
            order.settle_type = "shopping_periodic"
            order.settle_time = datetime.now(timezone.utc).replace(tzinfo=None)
            await db.flush()

        return {
            "status": "completed",
            "message": "确认收货完成，余额已结算",
        }

    # ========== 合作商提现 ==========

    @staticmethod
    async def withdraw_from_balance(
        db: AsyncSession,
        merchant_id: int,
        amount: Decimal,
        withdraw_type: int,
        bank_card_no: Optional[str] = None,
        bank_name: Optional[str] = None,
    ) -> MerchantWithdrawRequest:
        """
        合作商提现申请（从泉水内部余额提现到微信商户号或银行卡）。
        """
        merchant_balance = await MerchantService.get_merchant_balance(db, merchant_id)
        
        if merchant_balance.withdrawable < amount:
            raise BadRequestException("可提现余额不足")

        # 校验银行卡信息
        if withdraw_type == 2 and (not bank_card_no or not bank_name):
            raise BadRequestException("提现到银行卡需要填写银行卡号和开户行")

        # 获取商户信息（用于微信商户号提现）
        merchant = await MerchantService.get_merchant(db, merchant_id)

        # 冻结余额
        merchant_balance.withdrawable -= amount
        merchant_balance.frozen_balance += amount
        await db.flush()

        # 创建提现请求
        withdraw = MerchantWithdrawRequest(
            merchant_id=merchant_id,
            amount=amount,
            withdraw_type=withdraw_type,
            status=0,  # 待审核
            bank_card_no=bank_card_no if withdraw_type == 2 else None,
            bank_name=bank_name if withdraw_type == 2 else None,
            sub_mch_id=merchant.sub_mch_id if withdraw_type == 1 else None,
        )
        db.add(withdraw)
        await db.flush()

        return withdraw

    # ========== 查询接口 ==========

    @staticmethod
    async def get_merchant_balance_info(
        db: AsyncSession,
        merchant_id: int,
    ) -> MerchantBalance:
        """查询合作商余额信息."""
        balance = await MerchantService.get_merchant_balance(db, merchant_id)
        return balance

    @staticmethod
    async def get_settlement_orders(
        db: AsyncSession,
        merchant_id: Optional[int] = None,
        user_id: Optional[int] = None,
        status: Optional[int] = None,
        biz_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[SettlementOrder], int]:
        """查询结算订单列表."""
        query = select(SettlementOrder)
        
        if merchant_id:
            query = query.where(SettlementOrder.merchant_id == merchant_id)
        if user_id:
            query = query.where(SettlementOrder.user_id == user_id)
        if status is not None:
            query = query.where(SettlementOrder.status == status)
        if biz_type:
            query = query.where(SettlementOrder.biz_type == biz_type)
        
        # Count total
        count_query = select(sa_func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        # Pagination
        query = query.order_by(desc(SettlementOrder.create_time))
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        result = await db.execute(query)
        orders = list(result.scalars().all())
        
        return orders, total

    @staticmethod
    async def get_merchant_records(
        db: AsyncSession,
        merchant_id: int,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[MerchantBalanceRecord], int]:
        """查询合作商余额到账记录."""
        query = (
            select(MerchantBalanceRecord)
            .where(MerchantBalanceRecord.merchant_id == merchant_id)
        )
        
        count_query = select(sa_func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0
        
        query = query.order_by(desc(MerchantBalanceRecord.create_time))
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        result = await db.execute(query)
        records = list(result.scalars().all())
        
        return records, total

    @staticmethod
    async def process_balance_pay(
        db: AsyncSession,
        merchant_id: int,
        user_id: int,
        balance_amount: Decimal,
        settle_mode: int,
        remark: Optional[str] = None,
    ) -> SettlementOrder:
        """
        余额消费统一入口。
        
        根据合作商选定的 settle_mode，路由到不同的结算流程。
        """
        # 1. 获取合作商
        merchant = await MerchantService.get_merchant(db, merchant_id)
        
        # 2. 扣减用户余额
        await AssetService._sub_asset(
            db, user_id, "balance", balance_amount,
            f"settlement_{settle_mode}", f"余额消费结算(order_type={settle_mode})"
        )
        
        # 3. 计算平台佣金和商户分成
        platform_fee = balance_amount * (merchant.commission_rate / Decimal("100"))
        merchant_share = balance_amount - platform_fee
        
        # 4. 创建结算订单
        order = await MerchantService.create_settlement_order(
            db=db,
            merchant_id=merchant_id,
            user_id=user_id,
            biz_type="balance_consumption" if settle_mode == 1 else "shopping",
            total_amount=balance_amount,
            balance_amount=balance_amount,
            merchant_share=merchant_share,
            platform_fee=platform_fee,
            settle_mode=settle_mode,
        )
        
        # 5. 根据结算模式路由
        if settle_mode == 1:
            # 即时到账（微信分账）
            await MerchantService.balance_pay_instant_settle(
                db, order.id, merchant, balance_amount,
                platform_fee, merchant_share,
            )
        elif settle_mode == 2:
            # 到账提现（内部余额）
            await MerchantService.balance_pay_to_merchant_account(
                db, order.id, merchant, balance_amount,
            )
        
        await db.flush()
        return order
