"""Create game_issues and game_bets tables.

Revision ID: 004
Revises: 003
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create game tables."""
    # --- Game Issues table ---
    op.create_table(
        "game_issues",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column(
            "game_type", sa.String(30), nullable=False,
            comment="游戏类型: btc/football/futures",
        ),
        sa.Column(
            "issue_number", sa.String(50), nullable=False,
            comment="期号",
        ),
        sa.Column(
            "issue_name", sa.String(200), nullable=True,
            comment="期号名称/描述",
        ),
        sa.Column(
            "status", sa.String(20), nullable=False,
            server_default="open",
            comment="状态: open/closed/settled/cancelled",
        ),
        sa.Column("result", sa.Text(), nullable=True, comment="开奖结果(JSON)"),
        sa.Column(
            "options", sa.Text(), nullable=True,
            comment="投注选项(JSON)",
        ),
        sa.Column(
            "total_bet_amount", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="总投注额",
        ),
        sa.Column(
            "open_time", sa.DateTime(), nullable=True, comment="开盘时间",
        ),
        sa.Column(
            "close_time", sa.DateTime(), nullable=True,
            comment="截止投注时间",
        ),
        sa.Column(
            "settle_time", sa.DateTime(), nullable=True, comment="结算时间",
        ),
        sa.Column(
            "create_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="创建时间",
        ),
        sa.Column(
            "update_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="更新时间",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="游戏期号表",
    )
    op.create_index("idx_game_issues_type", "game_issues", ["game_type"])
    op.create_index(
        "idx_game_issues_type_status", "game_issues", ["game_type", "status"],
    )

    # --- Game Bets table ---
    op.create_table(
        "game_bets",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column(
            "game_type", sa.String(30), nullable=False,
            comment="游戏类型: btc/football/futures",
        ),
        sa.Column(
            "issue_id", sa.BigInteger(), nullable=False, comment="期号ID",
        ),
        sa.Column(
            "option", sa.String(50), nullable=False, comment="投注选项",
        ),
        sa.Column(
            "bet_amount", sa.DECIMAL(16, 2), nullable=False,
            comment="投注金额(游戏币)",
        ),
        sa.Column(
            "odds", sa.DECIMAL(10, 4), nullable=False,
            comment="投注时的赔率",
        ),
        sa.Column(
            "status", sa.String(20), nullable=False,
            server_default="pending",
            comment="状态: pending/won/lost/refunded",
        ),
        sa.Column(
            "payout", sa.DECIMAL(16, 2), nullable=True, comment="派彩金额",
        ),
        sa.Column(
            "create_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="创建时间",
        ),
        sa.Column(
            "update_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="更新时间",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="游戏投注表",
    )
    op.create_index("idx_game_bets_user_id", "game_bets", ["user_id"])
    op.create_index("idx_game_bets_issue_id", "game_bets", ["issue_id"])
    op.create_index(
        "idx_game_bets_status", "game_bets", ["status"],
    )
    op.create_index(
        "idx_game_bets_user_status", "game_bets", ["user_id", "status"],
    )


def downgrade() -> None:
    """Drop game tables."""
    op.drop_table("game_bets")
    op.drop_table("game_issues")
