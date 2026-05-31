"""Pydantic models for dividend API schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DividendSnapshotResp(BaseModel):
    """Dividend snapshot response."""

    id: int
    snapshot_date: str
    total_quan_pool: float
    total_holders: int
    merkle_root: Optional[str] = None
    status: str
    create_time: Optional[str] = None


class UserDividendResp(BaseModel):
    """User dividend allocation in a snapshot."""

    id: int
    snapshot_id: int
    snapshot_date: Optional[str] = None
    quan_held: float
    dividend_amount: float
    claimed: bool
    claim_time: Optional[str] = None


class ClaimableDividendResp(BaseModel):
    """Claimable dividend entry (snapshot + user alloc)."""

    snapshot_id: int
    snapshot_date: str
    dividend_amount: float
    quan_held: float
    claimed: bool
    leaf_hash: Optional[str] = None
    merkle_proof: Optional[List[Dict[str, Any]]] = None


class DividendHistoryResp(BaseModel):
    """Paginated dividend history."""

    items: List[UserDividendResp]
    total: int
    page: int
    size: int
    total_pages: int
