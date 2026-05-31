"""Aggregate all v1 API routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.asset import router as asset_router
from app.api.v1.member import router as member_router
from app.api.v1.game import router as game_router
from app.api.v1.payment import router as payment_router
from app.api.v1.meituan import router as meituan_router
from app.api.v1.mall import router as mall_router
from app.api.v1.notification import router as notification_router
from app.api.v1.dividend import router as dividend_router
from app.api.v1.merchant import router as merchant_router
from app.api.v1.admin import router as admin_router

router = APIRouter(prefix="/api")

router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
router.include_router(asset_router, prefix="", tags=["Asset"])
router.include_router(member_router, prefix="", tags=["Member"])
router.include_router(game_router, prefix="", tags=["Game"])
router.include_router(payment_router, prefix="", tags=["Payment"])
router.include_router(meituan_router, prefix="", tags=["Meituan"])
router.include_router(mall_router, prefix="", tags=["Mall"])
router.include_router(notification_router, prefix="", tags=["Notification"])
router.include_router(dividend_router, prefix="", tags=["Dividend"])
router.include_router(merchant_router, prefix="", tags=["Merchant"])
router.include_router(admin_router, prefix="", tags=["Admin"])
