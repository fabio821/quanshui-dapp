"""Create user_exp, exp_logs, and level_benefits tables with seed data.

Revision ID: 003
Revises: 002
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


LEVEL_BENEFITS_DATA = [
    {
        "level": 1,
        "level_name": "泉水新芽",
        "min_exp": 0,
        "max_exp": 99,
        "benefits": '[]',
    },
    {
        "level": 2,
        "level_name": "泉水涓流",
        "min_exp": 100,
        "max_exp": 299,
        "benefits": '[{"name": "签到经验加成+50%", "type": "checkin_exp_bonus"}]',
    },
    {
        "level": 3,
        "level_name": "泉水溪流",
        "min_exp": 300,
        "max_exp": 699,
        "benefits": '[{"name": "每日签到额外+10水滴", "type": "checkin_drop_bonus"}]',
    },
    {
        "level": 4,
        "level_name": "泉水河流",
        "min_exp": 700,
        "max_exp": 1499,
        "benefits": '[{"name": "游戏投注手续费减至2.5%", "type": "game_fee_discount"}]',
    },
    {
        "level": 5,
        "level_name": "泉水湖泊",
        "min_exp": 1500,
        "max_exp": 2999,
        "benefits": '[{"name": "每日签到额外+20水滴", "type": "checkin_drop_bonus"}, {"name": "游戏投注手续费减至2%", "type": "game_fee_discount"}]',
    },
    {
        "level": 6,
        "level_name": "泉水海洋",
        "min_exp": 3000,
        "max_exp": 0,
        "benefits": '[{"name": "全部游戏手续费减免", "type": "game_fee_exempt"}, {"name": "签到额外+50水滴", "type": "checkin_drop_bonus"}, {"name": "专属社区身份标识", "type": "exclusive_badge"}]',
    },
]


def upgrade() -> None:
    """Create member tables and seed level data."""
    # --- User Exp table ---
    op.create_table(
        "user_exp",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column(
            "level", sa.SmallInteger(), nullable=False,
            server_default="1", comment="当前等级",
        ),
        sa.Column(
            "total_exp", sa.Integer(), nullable=False,
            server_default="0", comment="累计经验值",
        ),
        sa.Column(
            "current_exp", sa.Integer(), nullable=False,
            server_default="0", comment="当前等级经验值",
        ),
        sa.Column(
            "checkin_streak", sa.Integer(), nullable=False,
            server_default="0", comment="连续签到天数",
        ),
        sa.Column(
            "total_checkins", sa.Integer(), nullable=False,
            server_default="0", comment="累计签到次数",
        ),
        sa.Column(
            "last_checkin_date", sa.Date(), nullable=True,
            comment="最后签到日期",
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
        sa.UniqueConstraint("user_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="用户经验表",
    )
    op.create_index("idx_exp_user_id", "user_exp", ["user_id"])
    op.create_index("idx_exp_level", "user_exp", ["level"])

    # --- Exp Logs table ---
    op.create_table(
        "exp_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column(
            "amount", sa.Integer(), nullable=False,
            comment="经验变动数量(正=增加,负=减少)",
        ),
        sa.Column(
            "source", sa.String(50), nullable=False,
            comment="经验来源: checkin/game/achievement/admin/etc",
        ),
        sa.Column(
            "reference_id", sa.String(100), nullable=True,
            comment="关联业务ID",
        ),
        sa.Column("note", sa.Text(), nullable=True, comment="备注"),
        sa.Column(
            "create_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="创建时间",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="经验变动日志表",
    )
    op.create_index("idx_exp_logs_user_id", "exp_logs", ["user_id"])
    op.create_index("idx_exp_logs_source", "exp_logs", ["source"])

    # --- Level Benefits table ---
    op.create_table(
        "level_benefits",
        sa.Column("id", sa.SmallInteger(), autoincrement=True, nullable=False),
        sa.Column(
            "level", sa.SmallInteger(), nullable=False, unique=True,
            comment="等级(1-6)",
        ),
        sa.Column(
            "level_name", sa.String(50), nullable=False,
            comment="等级名称",
        ),
        sa.Column(
            "min_exp", sa.Integer(), nullable=False,
            comment="本级最低经验值",
        ),
        sa.Column(
            "max_exp", sa.Integer(), nullable=False,
            comment="本级最高经验值(0=无上限)",
        ),
        sa.Column(
            "benefits", sa.Text(), nullable=True,
            comment="权益描述(JSON)",
        ),
        sa.Column(
            "create_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="创建时间",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="等级权益表",
    )

    # Seed 6 levels
    level_table = sa.table(
        "level_benefits",
        sa.column("level", sa.SmallInteger),
        sa.column("level_name", sa.String),
        sa.column("min_exp", sa.Integer),
        sa.column("max_exp", sa.Integer),
        sa.column("benefits", sa.Text),
    )
    op.bulk_insert(level_table, LEVEL_BENEFITS_DATA)

    op.create_index("idx_level_benefits_level", "level_benefits", ["level"])


def downgrade() -> None:
    """Drop member tables."""
    op.drop_table("level_benefits")
    op.drop_table("exp_logs")
    op.drop_table("user_exp")
