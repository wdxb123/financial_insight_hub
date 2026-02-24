"""
决策 Agent 节点：根据 collected_data、technical_results 与估值结果，用 LLM 输出投资结论与建议，写入 decision。
"""
from typing import Any

from state import State
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from tools.data_sources import get_financials, get_stock_prices
from tools.valuation import get_pe_pb, compute_pe, compute_pb

import os
from dotenv import load_dotenv


GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
load_dotenv(override=True)

def decision_node(state: State) -> dict[str, Any]:
    """综合数据摘要、技术结论与估值，输出投资结论与建议。"""
    symbol = (state.get("symbol") or "").strip()
    research_task = (state.get("research_task") or "").strip()
    collected_data = state.get("collected_data") or {}
    technical_results = state.get("technical_results") or {}

    if not symbol:
        return {
            "decision": "",
            "human_input_pending": True,
            "error_or_skip": "缺少 symbol，无法做决策",
        }
    
    financials = collected_data.get("financials") or get_financials(symbol)
    # 优先 AKShare 直接取 PE/PB，失败再用价格+财报自算
    pe_pb = get_pe_pb(symbol)
    pe = pe_pb.get("pe")
    pb = pe_pb.get("pb")
    if pe is None or pb is None:
        if pe is None:
            pe = compute_pe(symbol)  # stock_zh_a_spot_em
        if pb is None:
            prices = get_stock_prices(symbol, count=60)
            price = (prices[-1] if prices else 0.0)
            bps = financials.get("bps") or financials.get("book_value") or 0.0
            pb = compute_pb(price, bps) if bps else None
    valuation_text = f"PE={pe}, PB={pb}" if (pe is not None or pb is not None) else "估值数据不足"

    data_summary = collected_data.get("summary", "")
    tech_conclusion = technical_results.get("conclusion", "") or technical_results.get("signal", "")

    user_content = f"""研究任务: {research_task}
    标的: {symbol}

    数据摘要:
    {data_summary}

    技术面结论:
    {tech_conclusion}

    估值: {valuation_text}

    请综合以上信息，给出简短投资结论与建议（1–3 句话）。"""

    
    llm =  ChatOpenAI(
    model="gemini-2.5-flash",
    base_url=GEMINI_BASE_URL,
    api_key=os.getenv("GEMINI_API_KEY"),
    )
    sys_msg = SystemMessage(content="你是投资研究助手，根据数据摘要、技术结论与估值，给出简洁的投资结论与建议。只输出结论文本，不要代码或多余格式。")
    user_msg = HumanMessage(content=user_content)
    resp = llm.invoke([sys_msg, user_msg])
    decision = (resp.content or "").strip()
    return {"decision": decision}