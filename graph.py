"""
LangGraph 图：数据采集 → 技术分析 → 决策，三节点顺序执行。
"""
from langgraph.graph import StateGraph, START, END
from state import State
from agents.data_agent import data_collection_node
from agents.technical_agent import technical_analysis_node
from agents.decision_agent import decision_node
from langgraph.checkpoint.memory import MemorySaver

graph = StateGraph(State)

graph.add_node("data_collection", data_collection_node)
graph.add_node("technical_analysis", technical_analysis_node)
graph.add_node("decision", decision_node)

graph.add_edge(START, "data_collection")
graph.add_edge("data_collection", "technical_analysis")
graph.add_edge("technical_analysis", "decision")
graph.add_edge("decision", END)

# SqliteSaver.from_conn_string() 返回的是 context manager，不能直接传 compile；
# 用 MemorySaver 即可正常运行；要持久化需在 run.py 里 with SqliteSaver... as cp 再 compile。
checkpointer = MemorySaver()
app = graph.compile(checkpointer=checkpointer)