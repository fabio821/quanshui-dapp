"""Asset management API routes — 6 endpoints for user assets operations."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.schemas.asset import MintBalanceReq, MintQuanReq, RedeemQuanReq
from app.services.asset_service import AssetService

router = APIRouter()


@router.get("/assets", summary="获取用户全部资产")
async def get_assets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the full asset snapshot for the authenticated user.

    Returns all 5 asset types: drop_balance, quan_balance, balance,
    game_balance, gold.
    """
    assets = await AssetService.get_assets(db=db, user_id=current_user.id)
    return success_response(data=assets.to_dict())


@router.post("/mint/quan", summary="水滴→泉晶")
async def mint_quan(
    req: MintQuanReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mint QUAN from DROP at a 100:1 ratio.

    - 100 DROP → 1 QUAN
    - drop_amount must be a multiple of 100
    - Atomic transaction: DROP subtracted, QUAN added
    """
    result = await AssetService.mint_quan(
        db=db,
        user_id=current_user.id,
        drop_amount=req.drop_amount,
    )
    return success_response(data=result, message="铸币成功")


@router.post("/mint/balance", summary="水滴→余额")
async def mint_balance(
    req: MintBalanceReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mint BALANCE from DROP at a 100:1 ratio.

    - 100 DROP → 1元 BALANCE
    - drop_amount must be a multiple of 100
    - Atomic transaction
    """
    result = await AssetService.mint_balance(
        db=db,
        user_id=current_user.id,
        drop_amount=req.drop_amount,
    )
    return success_response(data=result, message="铸币成功")


@router.post("/redeem/quan", summary="泉晶→余额")
async def redeem_quan(
    req: RedeemQuanReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Redeem QUAN to BALANCE at a 1:1 ratio.

    - 1 QUAN → 1元 BALANCE
    - Atomic transaction
    """
    result = await AssetService.redeem_quan_to_balance(
        db=db,
        user_id=current_user.id,
        quan_amount=req.quan_amount,
    )
    return success_response(data=result, message="兑换成功")


@router.get("/assets/logs", summary="资产变动流水")
async def get_asset_logs(
    operation_type: Optional[str] = Query(
        default=None, alias="type", description="按操作类型筛选"
    ),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated asset transaction logs for the authenticated user.

    Supports filtering by operation type (mint_quan, mint_balance,
    redeem_quan, checkin_reward, game_bet, game_payout, admin, etc.).
    Results are sorted newest-first.
    """
    result = await AssetService.get_asset_logs(
        db=db,
        user_id=current_user.id,
        operation_type=operation_type,
        page=page,
        size=size,
    )
    return success_response(data=result)
