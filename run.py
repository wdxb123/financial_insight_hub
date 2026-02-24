"""
主入口：启动新研究任务或恢复已有任务。
用法：
  新任务: python run.py --task "对600519做估值与趋势判断" --symbol 600519
  恢复:   python run.py --thread-id task-001 --human-input "用户补充的内容"
"""
import argparse
from graph import app


def main():
    parser = argparse.ArgumentParser(description="Financial Insight Hub")
    parser.add_argument("--task", type=str, default="", help="研究任务描述")
    parser.add_argument("--symbol", type=str, default="600519", help="股票代码")
    parser.add_argument("--thread-id", type=str, default="", help="恢复时传入的 thread_id")
    parser.add_argument("--human-input", type=str, default="", help="恢复时传入的人工回复")
    args = parser.parse_args()

    thread_id = args.thread_id or f"task-{args.symbol}-{id(args)}"

    if args.human_input and args.thread_id:
        result = app.invoke(
            {"human_input_value": args.human_input},
            config={"configurable": {"thread_id": args.thread_id}},
        )
    else:
        result = app.invoke(
            {"research_task": args.task or f"对{args.symbol}做估值与趋势判断", "symbol": args.symbol},
            config={"configurable": {"thread_id": thread_id}},
        )

    print("=== collected_data ===")
    print(result.get("collected_data", {}))
    print("=== technical_results ===")
    print(result.get("technical_results", {}))
    print("=== decision ===")
    print(result.get("decision", ""))


if __name__ == "__main__":
    main()