"""
简单评估：用固定 research_task 跑图，检查是否走到 END 且 decision 非空。
在项目根执行: python -m eval.run_eval
"""
import sys
from pathlib import Path

# 保证能 import 项目根模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from graph import app


def run_eval():
    cases = [
        {"research_task": "对600519做估值与趋势判断", "symbol": "600519"},
        {"research_task": "对000858做技术面与估值分析", "symbol": "000858"},
    ]
    ok = 0
    for i, state in enumerate(cases):
        try:
            result = app.invoke(
                state,
                config={"configurable": {"thread_id": f"eval-{i}"}},
            )
            has_decision = bool(result.get("decision"))
            if has_decision:
                ok += 1
            print(f"用例 {i+1} ({state['symbol']}): decision={'有' if has_decision else '无'}")
        except Exception as e:
            print(f"用例 {i+1} ({state['symbol']}): 报错 {e}")
    print(f"通过: {ok}/{len(cases)}")


if __name__ == "__main__":
    run_eval()