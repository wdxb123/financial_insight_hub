# Financial Insight Hub

基于 **LangGraph** 的多智能体 A 股研究流水线：数据采集 → 技术分析 → 决策，使用真实行情与财报数据，并暴露 **MCP** 工具供外部调用。

---

## 功能概览

- **数据采集 Agent**：拉取财报（AKShare 新浪）、研报（AKShare 东方财富），LLM 摘要后写入 `collected_data`。
- **技术分析 Agent**：用真实日线计算均线、金叉/死叉，LLM 总结后写入 `technical_results`。
- **决策 Agent**：综合数据摘要、技术结论与估值（PE/PB），输出投资结论与建议到 `decision`。
- **MCP Server**：对外提供 `get_financials`、`get_reports`、`compute_ma`、`get_quote`、`run_valuation` 等工具。

---

## 技术栈

| 类别     | 技术 |
|----------|------|
| 编排     | LangGraph（StateGraph + Checkpoint） |
| LLM      | LangChain OpenAI 兼容（如 Gemini） |
| 数据     | AKShare（财报、行情、研报）、东方财富 spot_em（PE/PB） |
| 协议     | MCP（FastMCP） |
| 配置     | python-dotenv + config |

---

## 项目结构

```
financial_insight_hub/
├── agents/           # 三个 Agent 节点
│   ├── data_agent.py       # 数据采集
│   ├── technical_agent.py # 技术分析
│   └── decision_agent.py  # 决策
├── tools/            # 数据与计算
│   ├── data_sources.py     # 财报、研报、行情（AKShare）
│   ├── technical.py       # 均线、金叉/死叉
│   └── valuation.py       # PE/PB（spot_em + 多源兜底）、DCF
├── mcp_server/       # MCP 服务
│   ├── financial_mcp.py    # 工具定义与暴露
│   └── test_mcp_client.py # 测试客户端
├── eval/             # 验证与测试
│   ├── run_eval.py        # 图流程评估
│   └── test_data_sources.py # 数据源与 PE/PB 测试
├── state.py          # LangGraph 状态定义
├── graph.py          # 图构建与编译
├── run.py            # 主入口
├── config.py         # 配置项
├── .env.example      # 环境变量模板
└── README.md
```

---

## 环境与依赖

- **Python**：3.10+
- **主要依赖**：`langgraph`、`langchain-openai`、`akshare`、`python-dotenv`、`mcp`（或 `mcp[cli]`）

```bash
# 建议在虚拟环境中安装
pip install langgraph langchain-openai langchain-core akshare python-dotenv mcp
```

复制环境变量并填入密钥：

```bash
cp .env.example .env
# 编辑 .env，至少配置 GEMINI_API_KEY（或你使用的 LLM API Key）
```

`.env.example` 中字段说明：

- `GEMINI_API_KEY`：LLM 调用（三个 Agent 使用）
- `CHECKPOINT_DB_PATH`：可选，SQLite checkpoint 路径（当前默认用 MemorySaver）
- 其余为可选（DeepSeek、HF、Serper、LangSmith 等）

---

## 运行方式

### 1. 主流程（新任务）

在项目根目录执行：

```bash
python run.py --task "对600519做估值与趋势判断" --symbol 600519
```

指定其他股票示例：

```bash
python run.py --symbol 000858 --task "对000858做技术面与估值分析"
```

输出会打印 `collected_data`、`technical_results`、`decision`。

### 2. 恢复任务（若有 human-in-the-loop）

```bash
python run.py --thread-id <thread_id> --human-input "用户补充的内容"
```

### 3. 评估

```bash
python -m eval.run_eval
```

使用固定用例跑图，检查是否产出 `decision`。

### 4. 数据源与 PE/PB 测试

```bash
python -m eval.test_data_sources
# 指定股票
python -m eval.test_data_sources 600519 000858
```

会拉取原始 AKShare 数据、封装结果，并校验 `get_stock_prices`、PE/PB（stock_zh_a_spot_em）等。

### 5. MCP Server

```bash
python mcp_server/financial_mcp.py
```

以 stdio 方式启动 MCP 服务，对外暴露财报、研报、均线、报价、估值等工具。

---

## 数据与设计说明

- **财报**：AKShare 新浪利润表/资产负债表，取最近一期；EPS 按报告期年化（季报×4/3 等）后用于估值口径。
- **行情**：AKShare 日线 `stock_zh_a_hist`，按日期升序取最近 N 条，技术分析与估值共用。
- **研报**：AKShare 东方财富 `stock_research_report_em`，失败时回退 mock。
- **PE/PB**：优先从 `stock_zh_a_spot_em` 取（**动态市盈率** + 市净率），与常见行情页一致；取不到再走东财个股/百度/乐咕乐股；仍无则用价格+财报自算（compute_pb 需每股净资产 bps，非总权益）。
- **Checkpoint**：当前使用 `MemorySaver`；若需持久化，可在 `run.py` 内使用 `with SqliteSaver.from_conn_string(...) as cp` 再 `compile` 并执行 invoke。

---

## 可扩展方向

- 将 Checkpoint 改为 Sqlite/Postgres，支持断点恢复与多会话。
- 增加 human-in-the-loop 边，在决策前插入人工确认。
- 技术指标：突破均线、更多周期均线、波动率等。
- 估值：接入更多 PE/PB 源或 TTM 口径，DCF 与财务数据打通。
- MCP 以 HTTP/SSE 部署，供前端或其他 Agent 调用。

---

## License

MIT.
