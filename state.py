"""
LangGraph 状态定义：各节点读写的字段。
"""
from typing import Optional
from typing_extensions import TypedDict


class State(TypedDict, total=False):
    """图状态：节点只返回需要更新的键，LangGraph 会做 merge。"""

    research_task: str
    symbol: str
    collected_data: dict
    technical_results: dict
    decision: str
    human_input_pending: bool
    human_input_value: Optional[str]
    error_or_skip: Optional[str]