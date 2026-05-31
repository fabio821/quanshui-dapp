"""SQLAlchemy ORM models for game issues and bets."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from sqlalchemy.types import DECIMAL


class GameIssue(Base):
    """Game issue/round — defines a betting round for a specific game type.

    Supports three game types: BTC price prediction, football match, futures.
    """

    __tablename__ = "game_issues"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    game_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True, comment="游戏类型: btc/football/futures"
    )
    issue_number: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="期号"
    )
    issue_name: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="期号名称/描述"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="open", server_default="open",
        comment="状态: open/closed/settled/cancelled",
    )
    result: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="开奖结果(JSON)"
    )
    options: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="投注选项(JSON): e.g. [\"up\",\"down\"] or team names"
    )
    total_bet_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, default=0, server_default="0.00",
        comment="总投注额",
    )
    open_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="开盘时间"
    )
    close_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="截止投注时间"
    )
    settle_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="结算时间"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )

    def __repr__(self) -> str:
        return (
            f"<GameIssue(id={self.id}, type={self.game_type}, "
            f"num={self.issue_number}, status={self.status})>"
        )


class GameBet(Base):
    """User bet record — tracks individual bets placed by users."""

    __tablename__ = "game_bets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="用户ID"
    )
    game_type: Mapped[str] = mapped_column(
        String(30), nullable=False, comment="游戏类型: btc/football/futures"
    )
    issue_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, index=True, comment="期号ID"
    )
    option: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="投注选项"
    )
    bet_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(16, 2), nullable=False, comment="投注金额(游戏币)"
    )
    odds: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 4), nullable=False, comment="投注时的赔率"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending",
        comment="状态: pending/won/lost/refunded",
    )
    payout: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(16, 2), nullable=True, comment="派彩金额"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, comment="创建时间"
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )

    def __repr__(self) -> str:
        return (
            f"<GameBet(id={self.id}, user_id={self.user_id}, "
            f"issue={self.issue_id}, opt={self.option}, "
            f"amount={self.bet_amount}, status={self.status})>"
        )
