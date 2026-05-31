#!/usr/bin/env python3
"""
泉水生活 MCP 服务器
集合：美团商旅 · 币安行情 · 世界杯赛事 · MCN自媒体
"""
import os, sys, importlib
from pathlib import Path
from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv()

# ── 创建 MCP 服务器 ──────────────────────────────
mcp = FastMCP("泉水生活")

# ── 注册各模块 ──────────────────────────────────
MODULES = ["meituan", "binance", "worldcup", "social"]

def register_modules():
    """动态注册所有模块"""
    base = Path(__file__).parent
    sys.path.insert(0, str(base))
    for mod_name in MODULES:
        try:
            mod = importlib.import_module(f"modules.{mod_name}")
            if hasattr(mod, "register_tools"):
                mod.register_tools(mcp)
                print(f"  ✅ {mod_name} 模块已注册")
            else:
                print(f"  ⚠️  {mod_name} 无 register_tools 函数")
        except Exception as e:
            print(f"  ❌ {mod_name} 模块加载失败: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("  泉水生活 MCP 服务器 v1.0")
    print("  美团商旅 · 币安行情 · 世界杯 · MCN")
    print("=" * 50)
    print("\n注册模块:")
    register_modules()
    print(f"\n启动 MCP 服务 (SSE :{os.getenv('MCP_PORT', '8089')}) ...")
    mcp.run(transport="sse", host="0.0.0.0", port=int(os.getenv("MCP_PORT", "8089")))
