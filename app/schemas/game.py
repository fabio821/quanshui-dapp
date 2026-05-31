"""Pydantic models for game betting API request/response schemas."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# --- Request Schemas ---


class PlaceBetReq(BaseModel):
    """Request schema for placing a bet."""

    issue_id: int = Field(..., description="期号ID", gt=0)
    option: str = Field(..., description="投注选项", min_length=1, max_length=50)
    amount: Decimal = Field(..., description="投注金额(游戏币)", gt=0)


# --- Response Schemas ---


class GameIssueResp(BaseModel):
    """Response schema for a game issue/round."""

    id: int
    game_type: str
    issue_number: str
    issue_name: Optional[str] = None
    status: str
    result: Optional[str] = None
    options: Optional[str] = None
    total_bet_amount: float = 0.0
    open_time: Optional[str] = None
    close_time: Optional[str] = None
    settle_time: Optional[str] = None
    create_time: Optional[str] = None


class GameBetResp(BaseModel):
    """Response schema for a bet record."""

    id: int
    user_id: int
    game_type: str
    issue_id: int
    option: str
    bet_amount: float
    odds: float
    status: str
    payout: Optional[float] = None
    create_time: Optional[str] = None
    update_time: Optional[str] = None


class BetResultResp(BaseModel):
    """Response after placing a bet."""

    bet_id: int
    game_type: str
    issue_number: Optional[str] = None
    option: str
    bet_amount: float
    odds: float
    balance_after: float
    message: str = "投注成功"
