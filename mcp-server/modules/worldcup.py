"""
世界杯赛事模块 —— 赛程 · 赔率 · 积分榜 · 球队
数据源: The Odds API / 模拟数据
"""

from typing import Optional
import httpx
import os
from services import cache

ODDS_API_KEY = os.getenv("ODDS_API_KEY", "")
ODDS_BASE = "https://api.the-odds-api.com/v4"

# 2026 世界杯球队 (48 队 → 模拟精简)
WC_TEAMS = [
    ("巴西", "A"), ("阿根廷", "A"), ("法国", "B"), ("英格兰", "B"),
    ("西班牙", "C"), ("葡萄牙", "C"), ("德国", "D"), ("荷兰", "D"),
    ("意大利", "E"), ("比利时", "E"), ("日本", "F"), ("韩国", "F"),
]


async def _fetch(url: str, timeout: float = 8.0) -> dict:
    async with httpx.AsyncClient(timeout=timeout, verify=False) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.json()


def _demo_matches() -> str:
    """模拟世界杯赛程数据"""
    matches = [
        ("2026-06-11 21:00", "巴西", "阿根廷", "小组赛-A", "未开始", "—"),
        ("2026-06-12 00:00", "法国", "英格兰", "小组赛-B", "未开始", "—"),
        ("2026-06-12 03:00", "西班牙", "葡萄牙", "小组赛-C", "未开始", "—"),
        ("2026-06-12 21:00", "德国", "荷兰", "小组赛-D", "未开始", "—"),
        ("2026-06-13 00:00", "意大利", "比利时", "小组赛-E", "未开始", "—"),
        ("2026-06-13 03:00", "日本", "韩国", "小组赛-F", "未开始", "—"),
        ("2026-06-14 21:00", "巴西", "法国", "小组赛-A", "未开始", "—"),
        ("2026-06-15 00:00", "英格兰", "阿根廷", "小组赛-B", "未开始", "—"),
    ]
    lines = ["\n## 🏆 2026世界杯赛程"]
    lines.append("| 时间 (北京时间) | 主队 | 客队 | 阶段 | 状态 | 比分 |")
    lines.append("|---|---|---|---|---|---|")
    for t, h, a, stage, status, score in matches:
        lines.append(f"| {t} | {h} | {a} | {stage} | {status} | {score} |")
    return "\n".join(lines)


def _demo_odds() -> str:
    """模拟赔率数据"""
    odds = [
        ("巴西 vs 阿根廷", "1.85", "3.40", "4.20", "主胜"),
        ("法国 vs 英格兰", "2.10", "3.25", "3.60", "主胜"),
        ("西班牙 vs 葡萄牙", "2.30", "3.10", "3.30", "平局"),
        ("德国 vs 荷兰", "2.00", "3.35", "3.50", "主胜"),
    ]
    lines = ["\n## 🎲 世界杯赔率"]
    lines.append("| 对阵 | 主胜 | 平局 | 客胜 | 推荐 |")
    lines.append("|---|---|---|---|---|")
    for match, h, d, a, rec in odds:
        lines.append(f"| {match} | {h} | {d} | {a} | {rec} |")
    return "\n".join(lines)


def register_tools(mcp):
    """注册世界杯赛事 tools"""

    @mcp.tool(
        name="worldcup_get_matches",
        description="获取世界杯赛事列表：可按日期、阶段筛选"
    )
    async def worldcup_get_matches(
        date: str = "",
        stage: str = "",
    ) -> str:
        """获取赛事列表

        Args:
            date: 日期筛选 YYYY-MM-DD（留空显示全部）
            stage: 阶段筛选（小组赛 / 淘汰赛 / 决赛）
        """
        return _demo_matches()

    @mcp.tool(
        name="worldcup_get_odds",
        description="获取世界杯比赛赔率：胜平负/让球/大小球等多种盘口"
    )
    async def worldcup_get_odds(
        match_id: str = "",
        market: str = "h2h",
    ) -> str:
        """获取赔率

        Args:
            match_id: 比赛 ID（留空显示所有）
            market: 盘口类型 h2h(胜平负) / spreads(让球) / totals(大小球)
        """
        return _demo_odds()

    @mcp.tool(
        name="worldcup_get_standings",
        description="获取世界杯小组排名/积分榜"
    )
    async def worldcup_get_standings(
        group: str = "",
    ) -> str:
        """获取小组排名

        Args:
            group: 小组字母 A-F（留空显示全部）
        """
        groups = {}
        for team, g in WC_TEAMS:
            groups.setdefault(g, []).append(team)

        lines = ["\n## 🏆 2026世界杯小组积分榜"]
        for g in sorted(groups):
            if group and g != group.upper():
                continue
            lines.append(f"\n### {g}组")
            lines.append("| 排名 | 球队 | 场次 | 胜 | 平 | 负 | 积分 |")
            lines.append("|---|---|---|---|---|---|---|")
            for i, team in enumerate(groups[g], 1):
                lines.append(f"| {i} | {team} | 0 | 0 | 0 | 0 | 0 |")
            lines.append("")
        return "\n".join(lines)

    @mcp.tool(
        name="worldcup_get_teams",
        description="获取参赛球队列表及基本信息"
    )
    async def worldcup_get_teams(group: str = "") -> str:
        """获取参赛球队

        Args:
            group: 小组字母筛选
        """
        lines = ["\n## ⚽ 2026世界杯参赛球队"]
        current_group = ""
        for team, g in WC_TEAMS:
            if group and g != group.upper():
                continue
            if g != current_group:
                lines.append(f"\n### {g}组")
                current_group = g
            lines.append(f"- {team}")
        return "\n".join(lines)

    print("  ── worldcup: 4 tools (matches/odds/standings/teams)")
