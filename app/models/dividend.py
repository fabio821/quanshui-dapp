"""SQLAlchemy ORM models for daily dividend snapshots."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from sqlalchemy.types import DECIMAL


class DividendSnapshot(Base):
    """Daily dividend snapshot — records the Merkle root and pool info."""

    __tablename__ = "dividend_snapshots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    snapshot_date: Mapped[date] = mapped_column(
        Date, nullable=False, unique=True, index=True, comment="快照日期"
    )
    total_quan_pool: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="总QUAN分红池",
    )
    total_holders: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0",
        comment="持有QUAN的用户数",
    )
    merkle_root: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, comment="Merkle Root"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending",
        comment="状态: pending/distributed",
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<DividendSnapshot(date={self.snapshot_date}, "
            f"pool={self.total_quan_pool}, root={self.merkle_root})>"
        )


class UserDividendSnapshot(Base):
    """Per-user dividend allocation in a snapshot."""

    __tablename__ = "user_dividend_snapshots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    snapshot_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="快照ID"
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    quan_held: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="持有QUAN数量",
    )
    dividend_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="应得分红(QUAN)",
    )
    merkle_proof: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Merkle证明(JSON)"
    )
    leaf_hash: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, comment="叶子节点哈希"
    )
    claimed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0",
        comment="是否已领取",
    )
    claim_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="领取时间"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )

    def __repr__(self) -> str:
        return (
            f"<UserDividendSnapshot(snapshot={self.snapshot_id}, "
            f"user_id={self.user_id}, amount={self.dividend_amount}, "
            f"claimed={self.claimed})>"
        )
