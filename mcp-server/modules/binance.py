"""
币安行情模块 —— 实时价格 · K线 · 深度 · 24h统计 · 交易对
优先使用 REST API 获取数据，缓存实现毫秒级读取
"""

from typing import Optional
import httpx
import os
from services import price_cache

# 优先使用 OKX（国内可访问），回退 Binance
OKX_BASE = "https://www.okx.com"
BINANCE_BASE = "https://api.binance.com"

SYMBOL_MAP = {
    "BTC": "BTC-USDT", "ETH": "ETH-USDT", "BNB": "BNB-USDT",
    "SOL": "SOL-USDT", "XRP": "XRP-USDT", "DOGE": "DOGE-USDT",
    "ADA": "ADA-USDT", "AVAX": "AVAX-USDT", "DOT": "DOT-USDT",
}


async def _fetch(url: str, timeout: float = 5.0) -> dict:
    async with httpx.AsyncClient(timeout=timeout, verify=False) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.json()


async def _okx_price(symbol: str = "BTC-USDT") -> Optional[dict]:
    """从 OKX 获取实时价格"""
    try:
        data = await _fetch(f"{OKX_BASE}/api/v5/market/ticker?instId={symbol}")
        if data.get("code") == "0" and data.get("data"):
            ticker = data["data"][0]
            return {
                "symbol": symbol,
                "price": ticker.get("last", "0"),
                "high": ticker.get("high24h", "0"),
                "low": ticker.get("low24h", "0"),
                "volume": ticker.get("vol24h", "0"),
                "change": ticker.get("change24h", "0"),
                "source": "OKX",
            }
    except Exception:
        return None


async def _binance_price(symbol: str = "BTCUSDT") -> Optional[dict]:
    """从 Binance 获取实时价格"""
    try:
        data = await _fetch(f"{BINANCE_BASE}/api/v3/ticker/24hr?symbol={symbol}")
        return {
            "symbol": symbol,
            "price": data.get("lastPrice", "0"),
            "high": data.get("highPrice", "0"),
            "low": data.get("lowPrice", "0"),
            "volume": data.get("volume", "0"),
            "change": data.get("priceChangePercent", "0"),
            "source": "Binance",
        }
    except Exception:
        return None


async def _get_price(symbol: str) -> dict:
    """智能获取价格：缓存 → OKX → Binance"""
    norm = symbol.upper().replace("-", "")
    if len(norm) <= 5 and not norm.endswith("USDT"):
        okx_sym = SYMBOL_MAP.get(norm, f"{norm}-USDT")
        binance_sym = f"{norm}USDT"
    else:
        okx_sym = norm if "-" in norm else f"{norm[:3]}-{norm[3:]}"
        binance_sym = norm.replace("-", "")

    # 缓存命中
    cached = price_cache.get(f"price:{okx_sym}")
    if cached and price_cache.age_ms < 2000:
        return cached

    # OKX 优先
    result = await _okx_price(okx_sym)
    if result:
        price_cache.update(okx_sym, result)
        return result

    # Binance 回退
    result = await _binance_price(binance_sym)
    if result:
        price_cache.update(binance_sym, result)
        return result

    return {"symbol": symbol, "price": "N/A", "source": "unavailable"}


def register_tools(mcp):
    """注册币安行情 tools"""

    @mcp.tool(
        name="binance_get_ticker",
        description="获取加密货币实时价格（毫秒级缓存）。支持 BTC/ETH/BNB/SOL/XRP 等主流币种"
    )
    async def binance_get_ticker(symbol: str = "BTC") -> str:
        """获取实时价格

        Args:
            symbol: 币种符号，如 BTC / ETH / SOL / BTC-USDT
        """
        data = await _get_price(symbol)
        src = data.get("source", "cache")
        cache_age = f"{price_cache.age_ms:.0f}ms" if price_cache.age_ms >= 0 else "N/A"

        lines = [f"\n## 📈 {data['symbol']} 实时行情"]
        lines.append(f"| 指标 | 数值 |")
        lines.append(f"|---|---|")
        lines.append(f"| 最新价 | **{data.get('price', 'N/A')} USDT** |")
        lines.append(f"| 24h最高 | {data.get('high', 'N/A')} |")
        lines.append(f"| 24h最低 | {data.get('low', 'N/A')} |")
        lines.append(f"| 24h成交量 | {data.get('volume', 'N/A')} |")
        lines.append(f"| 24h涨跌 | {data.get('change', 'N/A')}% |")
        lines.append(f"| 数据源 | {src} |")
        lines.append(f"| 缓存延迟 | {cache_age} |")
        return "\n".join(lines)

    @mcp.tool(
        name="binance_get_kline",
        description="获取K线数据：支持 1m/5m/15m/30m/1h/4h/1d 等时间周期"
    )
    async def binance_get_kline(
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 20,
    ) -> str:
        """获取K线数据

        Args:
            symbol: 币种符号（如 BTC）
            interval: 周期 1m/5m/15m/30m/1h/4h/1d/1w
            limit: 返回条数（最多 100）
        """
        okx_sym = SYMBOL_MAP.get(symbol.upper(), f"{symbol.upper()}-USDT")
        bar_map = {"1m":"1m","5m":"5m","15m":"15m","30m":"30m",
                   "1h":"1H","4h":"4H","1d":"1D","1w":"1W"}
        bar = bar_map.get(interval, "1H")

        try:
            url = f"{OKX_BASE}/api/v5/market/candles?instId={okx_sym}&bar={bar}&limit={min(limit,100)}"
            data = await _fetch(url)
            if data.get("code") == "0" and data.get("data"):
                candles = data["data"]
                lines = [f"\n## 📊 {symbol} K线 ({interval})"]
                lines.append("| 时间 | 开盘 | 最高 | 最低 | 收盘 | 成交量 |")
                lines.append("|---|---|---|---|---|---|")
                for c in candles[:limit]:
                    ts, o, h, l, c_close, vol, *_ = c
                    lines.append(f"| {ts[:16]} | {float(o):.2f} | {float(h):.2f} | {float(l):.2f} | {float(c_close):.2f} | {float(vol):.0f} |")
                return "\n".join(lines)
        except Exception:
            pass
        return f"❌ 获取 {symbol} K线数据失败（国内网络限制）"

    @mcp.tool(
        name="binance_get_orderbook",
        description="获取订单簿深度数据：买卖盘口前 N 档"
    )
    async def binance_get_orderbook(
        symbol: str = "BTC",
        limit: int = 5,
    ) -> str:
        """获取订单簿深度

        Args:
            symbol: 币种符号
            limit: 返回档位数（5/10/20）
        """
        okx_sym = SYMBOL_MAP.get(symbol.upper(), f"{symbol.upper()}-USDT")
        try:
            url = f"{OKX_BASE}/api/v5/market/books?instId={okx_sym}&sz={min(limit,20)}"
            data = await _fetch(url)
            if data.get("code") == "0" and data.get("data"):
                book = data["data"][0]
                bids = book.get("bids", [])
                asks = book.get("asks", [])

                lines = [f"\n## 📚 {symbol} 订单簿深度"]
                lines.append(f"\n### 卖盘 (Ask)")
                lines.append("| 价格(USDT) | 数量 | 金额 |")
                lines.append("|---|---|---|")
                for a in asks[:limit]:
                    p, sz, *_ = a
                    lines.append(f"| {float(p):.2f} | {float(sz):.4f} | {float(p)*float(sz):.2f} |")
                lines.append(f"\n### 买盘 (Bid)")
                lines.append("| 价格(USDT) | 数量 | 金额 |")
                lines.append("|---|---|---|")
                for b in bids[:limit]:
                    p, sz, *_ = b
                    lines.append(f"| {float(p):.2f} | {float(sz):.4f} | {float(p)*float(sz):.2f} |")
                return "\n".join(lines)
        except Exception:
            pass
        return f"❌ 获取 {symbol} 深度数据失败"

    @mcp.tool(
        name="binance_get_exchange_info",
        description="获取所有可交易币对信息及最新价格"
    )
    async def binance_get_exchange_info() -> str:
        """获取主流币种概览"""
        symbols = ["BTC-USDT", "ETH-USDT", "SOL-USDT", "BNB-USDT",
                   "XRP-USDT", "DOGE-USDT", "ADA-USDT", "AVAX-USDT"]
        lines = ["\n## 🌐 主流币种行情概览"]
        lines.append("| 币种 | 最新价(USDT) | 24h涨跌 | 数据源 |")
        lines.append("|---|---|---|---|")
        for sym in symbols:
            data = await _get_price(sym)
            price = data.get("price", "N/A")
            change = f"{data.get('change', 'N/A')}%"
            src = data.get("source", "—")
            lines.append(f"| {sym} | {price} | {change} | {src} |")
        return "\n".join(lines)

    print("  ── binance: 4 tools (ticker/kline/orderbook/exchange_info)")
