"""
技术分析 Agent 节点：根据 state 中的 symbol 计算均线与金叉/死叉，用 LLM 总结后写入 technical_results。
价格使用 data_sources 真实行情，失败时为空列表。
"""
from typing import Any
import os

from dotenv import load_dotenv
from state import State
from tools.technical import compute_ma, get_ma_cross_signal
from tools.data_sources import get_stock_prices
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
load_dotenv(override=True)


def _get_prices(symbol: str) -> list[float]:
    """优先真实行情（最近 60 个交易日收盘价），拉取失败则返回空列表。"""
    prices = get_stock_prices(symbol.strip(), count=60)
    return prices if prices else []

def technical_analysis_node(state: State) -> dict[str, Any]:
    """从 state 取 symbol，算均线与信号，LLM 总结后写入 technical_results。"""
    symbol = (state.get("symbol") or "").strip()
    if not symbol:
        return {
            "technical_results": {},
            "human_input_pending": True,
            "error_or_skip": "缺少 symbol，无法做技术分析",
        }

    prices = _get_prices(symbol)
    short_w, long_w = 2, 5
    ma_result = compute_ma(prices, long_w)
    signal = get_ma_cross_signal(prices, short_w, long_w) if len(prices) >= long_w else "无"
    ma_summary = ""
    if ma_result:
        valid = [x for x in ma_result if x is not None]
        if valid:
            ma_summary = f"最近均线值: {valid[-3:]}, 信号: {signal}"
    if not ma_summary:
        ma_summary = f"价格序列长度 {len(prices)}, 信号: {signal}"

    llm =  ChatOpenAI(
    model="gemini-2.5-flash",
    base_url=GEMINI_BASE_URL,
    api_key=os.getenv("GEMINI_API_KEY"),
    )

    sys_msg = SystemMessage(content="你是技术分析助手，用一两句话总结均线与多空信号。只输出结论，不要代码。")
    user_msg = HumanMessage(content=f"标的 {symbol}，{ma_summary}。请给出技术面结论。")
    resp = llm.invoke([sys_msg, user_msg])
    conclusion = (resp.content or "").strip()
    
    return {
        "technical_results": {
            "ma_summary": ma_summary,
            "signal": signal,
            "conclusion": conclusion,
        },
    }

    