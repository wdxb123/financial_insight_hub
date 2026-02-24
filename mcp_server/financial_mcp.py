"""
MCP Server：暴露财报、研报、均线、报价、估值等工具，供 LangGraph Agent 调用。
"""
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from mcp.server.fastmcp import FastMCP
from tools.data_sources import get_financials as ds_get_financials, get_reports as ds_get_reports
from tools.technical import compute_ma as tech_compute_ma
from tools.valuation import get_pe_pb, compute_pe, compute_pb
from tools.data_sources import (
    get_financials as ds_get_financials,
    get_reports as ds_get_reports,
    get_stock_prices as ds_get_stock_prices,
)

mcp = FastMCP("financial")

MOCK_PRICES: dict[str, list[float]] = {
    "600519": [1650, 1680, 1700, 1720, 1750, 1780, 1800, 1820, 1810, 1830],
    "000858": [120, 122, 121, 125, 128, 126, 130, 132, 131, 133],
}
DEFAULT_PRICES = [100.0] * 10


def _get_prices(symbol: str) -> list[float]:
    """优先 AKShare 真实日线收盘价，失败则用 mock。"""
    real = ds_get_stock_prices(symbol.strip(), count=60)
    if real:
        return real
    return MOCK_PRICES.get(symbol.strip(), DEFAULT_PRICES.copy())


def _get_price(symbol: str) -> float:
    prices = _get_prices(symbol)
    return prices[-1] if prices else 0.0


@mcp.tool()
def get_financials(symbol: str) -> dict:
    """获取指定股票的财务数据（营收、净利润、eps、bps 等）。"""
    return ds_get_financials(symbol) or {}


@mcp.tool()
def get_reports(symbol: str, report_type: str) -> list[dict]:
    """获取指定股票的年报或研报列表。report_type 可选 annual / research。"""
    return ds_get_reports(symbol, report_type) or []


@mcp.tool()
def compute_ma(symbol: str, window: int) -> list[float]:
    """计算指定股票价格序列的移动平均线。window 为均线周期（如 5、20）。"""
    prices = _get_prices(symbol)
   
    result = tech_compute_ma(prices, window)
    if result is None:
        return []
    return [float(x) for x in result if x is not None]


@mcp.tool()
def get_quote(symbol: str) -> float:
    """获取指定股票最新价（mock）。"""
    return _get_price(symbol)


@mcp.tool()
def run_valuation(symbol: str, method: str) -> dict:
    """按指定方法做估值。method 可选 pe / pb。优先 AKShare 接口，失败再自算。"""
    pe_pb = get_pe_pb(symbol)
    if method == "pe":
        val = pe_pb.get("pe")
        if val is None:
            val = compute_pe(symbol)  # stock_zh_a_spot_em
        return {"pe": val}
    if method == "pb":
        val = pe_pb.get("pb")
        if val is None:
            financials = ds_get_financials(symbol) or {}
            price = _get_price(symbol)
            bps = financials.get("bps") or financials.get("book_value") or 0.0
            val = compute_pb(price, bps) if bps else None
        return {"pb": val}
    return {"error": f"unknown method: {method}"}




if __name__ == "__main__":
    mcp.run(transport="stdio")