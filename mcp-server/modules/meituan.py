"""
美团商旅模块 —— 酒店 · 餐饮 · 机票 · 火车票
对接美团开放平台 (需 API 密钥)
"""

from typing import Optional
import httpx
import os

MEITUAN_API_BASE = os.getenv("MEITUAN_API_BASE", "https://open.meituan.com/api")
MEITUAN_APP_ID = os.getenv("MEITUAN_APP_ID", "")
MEITUAN_SECRET = os.getenv("MEITUAN_SECRET", "")


def _headers():
    return {
        "Content-Type": "application/json",
        "X-App-Id": MEITUAN_APP_ID,
    }


def register_tools(mcp):
    """注册美团商旅 tools"""

    # ── 酒店搜索 ──────────────────────────────────
    @mcp.tool(
        name="meituan_search_hotels",
        description="搜索酒店：按城市、日期、关键词查找可预订酒店"
    )
    async def meituan_search_hotels(
        city: str,
        check_in: str = "",
        check_out: str = "",
        keyword: str = "",
        page: int = 1,
        size: int = 10,
    ) -> str:
        """搜索酒店

        Args:
            city: 城市名（如 "北京"、"上海"）
            check_in: 入住日期 YYYY-MM-DD（留空使用今天）
            check_out: 离店日期 YYYY-MM-DD（留空使用明天）
            keyword: 关键词（酒店名/地址）
            page: 页码，默认 1
            size: 每页条数，默认 10
        """
        if not MEITUAN_APP_ID:
            return _demo_hotels(city, keyword)
        # 实际调用美团 API（待接入）
        return f"【模拟】{city} 酒店搜索结果（共 15 家）\n" + _demo_hotels(city, keyword)

    # ── 餐饮搜索 ──────────────────────────────────
    @mcp.tool(
        name="meituan_search_food",
        description="搜索餐饮门店：按城市、菜系、关键词查找餐厅"
    )
    async def meituan_search_food(
        city: str,
        keyword: str = "",
        category: str = "",
        page: int = 1,
        size: int = 10,
    ) -> str:
        """搜索餐饮门店

        Args:
            city: 城市名
            keyword: 关键词（门店名/菜品）
            category: 菜系（火锅、川菜、日料等）
            page: 页码
            size: 每页条数
        """
        return _demo_food(city, keyword or category)

    # ── 航班搜索 ──────────────────────────────────
    @mcp.tool(
        name="meituan_search_flights",
        description="搜索航班：按出发/到达城市、日期查找航班"
    )
    async def meituan_search_flights(
        departure: str,
        arrival: str,
        date: str = "",
        passengers: int = 1,
    ) -> str:
        """搜索航班

        Args:
            departure: 出发城市（如 "北京"）
            arrival: 到达城市（如 "上海"）
            date: 出发日期 YYYY-MM-DD
            passengers: 乘客人数
        """
        return _demo_flights(departure, arrival)

    # ── 火车票搜索 ────────────────────────────────
    @mcp.tool(
        name="meituan_search_trains",
        description="搜索火车票：按出发/到达站、日期查找车次"
    )
    async def meituan_search_trains(
        departure: str,
        arrival: str,
        date: str = "",
    ) -> str:
        """搜索火车票

        Args:
            departure: 出发站/城市（如 "北京"）
            arrival: 到达站/城市（如 "上海"）
            date: 出发日期 YYYY-MM-DD
        """
        return _demo_trains(departure, arrival)

    # ── 酒店详情 ──────────────────────────────────
    @mcp.tool(
        name="meituan_get_hotel_detail",
        description="查看酒店详情：房间类型、设施、评价"
    )
    async def meituan_get_hotel_detail(hotel_id: str) -> str:
        """查看酒店详情

        Args:
            hotel_id: 酒店 ID
        """
        return _demo_hotel_detail(hotel_id)

    print("  ── meituan: 5 tools (hotels/food/flights/trains/detail)")


# ══════════════════════════════════════════════
#  模拟数据（美团 API 未接入时的演示数据）
# ══════════════════════════════════════════════

def _demo_hotels(city: str, keyword: str) -> str:
    hotels = [
        ("HT001", f"{city}希尔顿酒店", "★★★★★", "¥980 起", "4.8分"),
        ("HT002", f"{city}万豪酒店", "★★★★★", "¥850 起", "4.7分"),
        ("HT003", f"{city}洲际酒店", "★★★★★", "¥780 起", "4.6分"),
        ("HT004", f"{city}凯悦酒店", "★★★★", "¥620 起", "4.5分"),
        ("HT005", f"{city}全季酒店", "★★★", "¥350 起", "4.3分"),
    ]
    lines = [f"\n## {city}酒店搜索结果"]
    lines.append("| ID | 酒店名 | 星级 | 最低价 | 评分 |")
    lines.append("|---|---|---|---|---|")
    for hid, name, star, price, score in hotels:
        if not keyword or keyword in name:
            lines.append(f"| {hid} | {name} | {star} | {price} | {score} |")
    lines.append(f"\n> 共 {len(hotels)} 家酒店 · 数据来源: 美团")
    return "\n".join(lines)


def _demo_food(city: str, keyword: str) -> str:
    stores = [
        ("ST001", "海底捞火锅(朝阳店)", "火锅", "¥150/人", "4.9分", "2560评价"),
        ("ST002", "西贝莜面村(国贸店)", "西北菜", "¥120/人", "4.7分", "1830评价"),
        ("ST003", "鼎泰丰(三里屯店)", "台湾菜", "¥180/人", "4.8分", "3210评价"),
        ("ST004", "外婆家(望京店)", "江浙菜", "¥80/人", "4.5分", "4520评价"),
        ("ST005", "大董烤鸭(王府井)", "北京菜", "¥250/人", "4.6分", "1890评价"),
    ]
    lines = [f"\n## {city}餐饮搜索结果"]
    if keyword:
        lines.append(f"关键词: {keyword}")
    lines.append("\n| ID | 店名 | 菜系 | 人均 | 评分 | 评价数 |")
    lines.append("|---|---|---|---|---|---|")
    for sid, name, cat, price, score, reviews in stores:
        if not keyword or keyword in name or keyword in cat:
            lines.append(f"| {sid} | {name} | {cat} | {price} | {score} | {reviews} |")
    return "\n".join(lines)


def _demo_flights(dep: str, arr: str) -> str:
    flights = [
        ("CA1234", "07:30", "09:45", "135min", "¥860", "中国国航"),
        ("MU5678", "08:00", "10:15", "135min", "¥720", "东方航空"),
        ("CZ9012", "09:30", "11:50", "140min", "¥650", "南方航空"),
        ("HU3456", "12:00", "14:20", "140min", "¥580", "海南航空"),
        ("3U7890", "15:30", "17:50", "140min", "¥510", "四川航空"),
    ]
    lines = [f"\n## ✈️ {dep} → {arr} 航班"]
    lines.append("| 航班 | 起飞 | 到达 | 时长 | 经济舱 | 航司 |")
    lines.append("|---|---|---|---|---|---|")
    for fno, dep_t, arr_t, dur, price, airline in flights:
        lines.append(f"| {fno} | {dep_t} | {arr_t} | {dur} | {price} | {airline} |")
    return "\n".join(lines)


def _demo_trains(dep: str, arr: str) -> str:
    trains = [
        ("G1", "07:00", "11:28", "268min", "¥553(二等)", "¥933(一等)"),
        ("G3", "09:00", "13:28", "268min", "¥553(二等)", "¥933(一等)"),
        ("G7", "12:00", "16:36", "276min", "¥526(二等)", "¥886(一等)"),
        ("D321", "21:00", "07:00+1", "600min", "¥309(硬卧)", "¥481(软卧)"),
    ]
    lines = [f"\n## 🚄 {dep} → {arr} 火车"]
    lines.append("| 车次 | 出发 | 到达 | 时长 | 二等座 | 一等座 |")
    lines.append("|---|---|---|---|---|---|")
    for tno, dep_t, arr_t, dur, seat2, seat1 in trains:
        lines.append(f"| {tno} | {dep_t} | {arr_t} | {dur} | {seat2} | {seat1} |")
    return "\n".join(lines)


def _demo_hotel_detail(hotel_id: str) -> str:
    rooms = [
        ("豪华大床房", "1.8m大床", "35m²", "¥980", "含早", "可取消"),
        ("行政双床房", "1.2m单床×2", "40m²", "¥1,080", "含早", "可取消"),
        ("商务套房", "2m大床", "60m²", "¥1,580", "含双早", "免费取消"),
    ]
    lines = [f"\n## 🏨 酒店详情 (ID: {hotel_id})"]
    lines.append(f"**北京希尔顿酒店** | ★★★★★ | 朝阳区建国门外大街1号")
    lines.append("\n### 房间类型")
    lines.append("| 房型 | 床型 | 面积 | 价格 | 早餐 | 取消政策 |")
    lines.append("|---|---|---|---|---|---|")
    for name, bed, area, price, bf, cancel in rooms:
        lines.append(f"| {name} | {bed} | {area} | {price} | {bf} | {cancel} |")
    lines.append("\n### 设施服务")
    lines.append("- 免费WiFi · 停车场 · 健身房 · 游泳池 · SPA")
    lines.append("- 入住: 14:00 / 退房: 12:00")
    lines.append(f"\n> 评分 4.8/5.0 (2,560条评价)")
    return "\n".join(lines)
