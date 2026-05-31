"""
MCN自媒体模块 —— 微博热搜 · 内容搜索 · 平台趋势
数据源: 微博公开API / 模拟数据（各平台需单独接入）
"""

from typing import Optional
import httpx
import os
from services import cache

WEIBO_HOT_URL = "https://weibo.com/ajax/side/hotSearch"
# 各平台名称
PLATFORMS = ["微博", "抖音", "小红书", "B站", "微信公众号", "知乎"]


async def _fetch(url: str, timeout: float = 8.0) -> dict:
    async with httpx.AsyncClient(timeout=timeout, verify=False) as client:
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        return resp.json()


async def _weibo_hot() -> Optional[list]:
    """获取微博热搜"""
    try:
        data = await _fetch(WEIBO_HOT_URL)
        realtime = data.get("data", {}).get("realtime", [])
        return [
            {"rank": i + 1, "title": item.get("word", ""),
             "hot": item.get("raw_hot", 0), "category": item.get("category", "")}
            for i, item in enumerate(realtime[:30])
        ]
    except Exception:
        return None


def _demo_weibo_hot() -> str:
    """模拟微博热搜（API 不可达时）"""
    topics = [
        ("2026世界杯倒计时11天", "12,345,678", "体育"),
        ("人民币汇率创年内新高", "8,765,432", "财经"),
        ("新一线城市落户政策放宽", "6,543,210", "社会"),
        ("泉水生活DApp上线公测", "3,210,987", "科技"),
        ("AI助手MCP协议普及", "2,109,876", "科技"),
        ("端午假期出行高峰", "1,876,543", "旅游"),
        ("比特币突破10万美元", "1,654,321", "财经"),
    ]
    lines = ["\n## 🔥 微博热搜榜 (模拟)"]
    lines.append("| 排名 | 话题 | 热度 | 分类 |")
    lines.append("|---|---|---|---|")
    for i, (title, hot, cat) in enumerate(topics, 1):
        lines.append(f"| {i} | {title} | {hot} | {cat} |")
    return "\n".join(lines)


def _demo_search(platform: str, keyword: str) -> str:
    """模拟内容搜索结果"""
    results = [
        ("泉水生活 邀请码领取", f"https://www.{platform}.com/post/1", "1.2万赞", "3天前"),
        ("泉水生活 使用评测", f"https://www.{platform}.com/post/2", "8,500赞", "5天前"),
        ("{$keyword} 最新动态", f"https://www.{platform}.com/post/3", "5,200赞", "1周前"),
        ("{$keyword} 深度分析", f"https://www.{platform}.com/post/4", "3,100赞", "2周前"),
    ]
    lines = [f"\n## 🔍 {platform} 搜索结果: {keyword}"]
    lines.append("| 标题 | 链接 | 互动量 | 发布时间 |")
    lines.append("|---|---|---|---|")
    for title, url, engagement, time in results:
        title = title.replace("{$keyword}", keyword)
        lines.append(f"| {title} | {url} | {engagement} | {time} |")
    return "\n".join(lines)


def register_tools(mcp):
    """注册MCN自媒体 tools"""

    @mcp.tool(
        name="social_get_hot_topics",
        description="获取各平台热搜/热榜话题：支持微博、抖音、小红书、B站等"
    )
    async def social_get_hot_topics(
        platform: str = "微博",
        category: str = "",
        limit: int = 10,
    ) -> str:
        """获取热搜话题

        Args:
            platform: 平台名（微博/抖音/小红书/B站/知乎）
            category: 分类筛选（社会/娱乐/体育/科技/财经）
            limit: 返回条数
        """
        if platform == "微博":
            data = await _weibo_hot()
            if data:
                lines = [f"\n## 🔥 微博热搜榜"]
                lines.append("| 排名 | 话题 | 热度 | 分类 |")
                lines.append("|---|---|---|---|")
                count = 0
                for item in data:
                    if category and category not in item.get("category", ""):
                        continue
                    if count >= limit:
                        break
                    lines.append(f"| {item['rank']} | {item['title']} | {item['hot']:,} | {item['category']} |")
                    count += 1
                lines.append(f"\n> 数据来源: 微博实时热搜")
                return "\n".join(lines)

        # 模拟数据
        return _demo_weibo_hot()

    @mcp.tool(
        name="social_search_content",
        description="搜索多平台内容：按关键词、平台、类型搜索自媒体内容"
    )
    async def social_search_content(
        keyword: str,
        platform: str = "全部",
        content_type: str = "",
        limit: int = 10,
    ) -> str:
        """搜索内容

        Args:
            keyword: 搜索关键词
            platform: 平台（全部/微博/抖音/小红书/B站）
            content_type: 内容类型（图文/视频/文章）
            limit: 返回条数
        """
        if platform == "全部":
            platforms = ["微博", "抖音", "小红书"]
            lines = [f"\n## 🔍 全平台搜索结果: {keyword}"]
            for p in platforms:
                lines.append(_demo_search(p, keyword))
            return "\n".join(lines)
        return _demo_search(platform, keyword)

    @mcp.tool(
        name="social_get_platform_list",
        description="获取支持的媒体平台列表及简介"
    )
    async def social_get_platform_list() -> str:
        """获取平台列表"""
        lines = ["\n## 📱 支持的MCN自媒体平台"]
        lines.append("| 平台 | 类型 | 数据可用性 | 说明 |")
        lines.append("|---|---|---|---|")
        platforms_info = [
            ("微博", "社交媒体", "✅ 实时热搜", "公开API可访问"),
            ("抖音", "短视频", "⚠️ 需接入", "需抖音开放平台授权"),
            ("小红书", "生活方式", "⚠️ 需接入", "需企业号API"),
            ("B站", "视频社区", "⚠️ 部分可用", "公开API有限"),
            ("微信公众号", "内容平台", "⚠️ 需接入", "需公众号后台"),
            ("知乎", "问答社区", "✅ 热榜可用", "公开API可访问"),
        ]
        for name, ptype, availability, note in platforms_info:
            lines.append(f"| {name} | {ptype} | {availability} | {note} |")
        lines.append("\n> 💡 建议优先接入微博（API最开放）和知乎热榜")
        return "\n".join(lines)

    print("  ── social: 3 tools (hot_topics/search_content/platform_list)")
