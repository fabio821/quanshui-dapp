"""Pydantic models for asset API request/response schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# --- Request Schemas ---


class MintQuanReq(BaseModel):
    """Request to mint QUAN from DROP (100 DROP → 1 QUAN)."""

    drop_amount: Decimal = Field(
        ..., description="消耗的水滴数量（必须是100的倍数）",
        gt=0,
    )

    @field_validator("drop_amount")
    @classmethod
    def validate_multiple_of_100(cls, v: Decimal) -> Decimal:
        if v % 100 != 0:
            raise ValueError("drop_amount 必须是 100 的倍数")
        return v


class MintBalanceReq(BaseModel):
    """Request to mint BALANCE from DROP (100 DROP → 1元 BAL)."""

    drop_amount: Decimal = Field(
        ..., description="消耗的水滴数量（必须是100的倍数）",
        gt=0,
    )

    @field_validator("drop_amount")
    @classmethod
    def validate_multiple_of_100(cls, v: Decimal) -> Decimal:
        if v % 100 != 0:
            raise ValueError("drop_amount 必须是 100 的倍数")
        return v


class RedeemQuanReq(BaseModel):
    """Request to redeem QUAN to BALANCE (1 QUAN → 1元 BAL)."""

    quan_amount: Decimal = Field(
        ..., description="兑换的泉晶数量",
        gt=0,
    )


class AssetLogQuery(BaseModel):
    """Query parameters for asset log listing."""

    type: Optional[str] = Field(default=None, description="操作类型筛选")
    page: int = Field(default=1, description="页码", ge=1)
    size: int = Field(default=10, description="每页数量", ge=1, le=100)


# --- Response Schemas ---


class UserAssetsResp(BaseModel):
    """Response schema for user assets."""

    drop_balance: float = Field(..., description="水滴余额")
    quan_balance: float = Field(..., description="泉晶余额")
    balance: float = Field(..., description="余额(元)")
    game_balance: float = Field(..., description="游戏币")
    gold: int = Field(..., description="金币")


class AssetLogResp(BaseModel):
    """Response schema for a single asset log entry."""

    id: int
    user_id: int
    asset_type: str
    change_amount: float
    balance_before: float
    balance_after: float
    operation_type: str
    reference_id: Optional[str] = None
    note: Optional[str] = None
    create_time: Optional[str] = None


class PaginatedAssetLogResp(BaseModel):
    """Response schema for paginated asset logs."""

    items: List[AssetLogResp]
    total: int
    page: int
    size: int
    total_pages: int
