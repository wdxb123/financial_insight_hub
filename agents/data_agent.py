"""
数据采集 Agent 节点：根据 state 中的 symbol 拉取财报与研报，用 LLM 摘要后写入 collected_data。
"""
from typing import Any

from state import State
from tools.data_sources import get_financials, get_reports
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import os
from dotenv import load_dotenv


GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
load_dotenv(override=True)

def data_collection_node(state: State) -> dict[str, Any]:
    """从 state 取 symbol 和 research_task，拉取财报与研报并摘要后写入 collected_data。"""
    symbol = (state.get("symbol") or "").strip()
    research_task = (state.get("research_task") or "").strip()

    if not symbol:
        return {
            "collected_data": {},
            "human_input_pending": True,
            "error_or_skip": "缺少 symbol，无法拉取数据",
        }
    
    financials = get_financials(symbol)
    reports = get_reports(symbol, "research")

    if not financials and not reports:
        return {
            "collected_data": {},
            "human_input_pending": True,
            "error_or_skip": "未获取到财报或研报数据",
        }
    
    data_parts = []
    if financials:
        data_parts.append(f"财报: {financials}")
    if reports:
        for i, r in enumerate(reports):
            title = r.get("title", "")
            summary = r.get("summary", "")
            data_parts.append(f"研报{i+1} {title}: {summary}")
    data_summary = "\n".join(data_parts) if data_parts else "无内容"

    llm =  ChatOpenAI(
    model="gemini-2.5-flash",
    base_url=GEMINI_BASE_URL,
    api_key=os.getenv("GEMINI_API_KEY"),
    )

    sys_msg = SystemMessage(content="你是数据摘要助手，根据财报和研报内容给出一段简短摘要，便于后续做估值与决策。只输出摘要文本，不要代码。")
    user_msg = HumanMessage(content=f"研究任务: {research_task}\n\n原始数据:\n{data_summary}\n\n请给出简短摘要。")
    resp = llm.invoke([sys_msg, user_msg])
    summary = (resp.content or "").strip()