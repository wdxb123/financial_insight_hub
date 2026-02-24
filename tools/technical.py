"""技术指标：均线、金叉/死叉信号。"""


def compute_ma(prices: list[float], window: int) -> list[float | None]:
    """
    计算滑动窗口均线，与 prices 等长。
    前 (window-1) 个位置无足够数据，填 None；之后为 window 日均值。
    """
    print(f"[mcp_server] ): 真实行情 {len(prices)} 条 最新价={prices[-3] if prices else 0.0}")
    if not prices or window <= 0:
        print(f"[technical] compute_ma: 无效输入 len(prices)={len(prices) if prices else 0}, window={window}，返回 []")
        return []
    n = len(prices)
    out: list[float | None] = [None] * n
    if window > n:
        print(f"[technical] compute_ma: window={window} > len(prices)={n}，无有效均线")
        return out
    for i in range(window - 1, n):
        out[i] = sum(prices[i - window + 1 : i + 1]) / window
    valid = [x for x in out if x is not None]
    last_three = valid[-3:] if len(valid) >= 3 else valid
    print(f"[technical] compute_ma: len(prices)={n}, window={window}, 有效均线 {len(valid)} 个, 最近值={last_three}")
    return out


def get_ma_cross_signal(
    prices: list[float], short_window: int, long_window: int
) -> str:
    """
    根据短期/长期均线判断金叉或死叉。
    金叉：短期均线自下上穿长期均线；死叉：自上下穿。
    数据不足或无交叉时返回 "无"。
    """
    if (
        not prices
        or short_window <= 0
        or long_window <= 0
        or short_window >= long_window
        or len(prices) < long_window
    ):
        print(f"[technical] get_ma_cross_signal: 条件不满足 len={len(prices) if prices else 0}, short={short_window}, long={long_window}，返回 无")
        return "无"
    short_ma = compute_ma(prices, short_window)
    long_ma = compute_ma(prices, long_window)
    # 取最后两个有效位置比较
    s1, s0 = short_ma[-2], short_ma[-1]
    l1, l0 = long_ma[-2], long_ma[-1]
    if s1 is None or s0 is None or l1 is None or l0 is None:
        print(f"[technical] get_ma_cross_signal: 最后两日短/长均线有 None (s1={s1}, s0={s0}, l1={l1}, l0={l0})，返回 无")
        return "无"
    if s1 <= l1 and s0 > l0:
        print(f"[technical] get_ma_cross_signal: 金叉 | 前日 short_ma={s1:.2f} long_ma={l1:.2f}, 当日 short_ma={s0:.2f} long_ma={l0:.2f}")
        return "金叉"
    if s1 >= l1 and s0 < l0:
        print(f"[technical] get_ma_cross_signal: 死叉 | 前日 short_ma={s1:.2f} long_ma={l1:.2f}, 当日 short_ma={s0:.2f} long_ma={l0:.2f}")
        return "死叉"
    print(f"[technical] get_ma_cross_signal: 无交叉 | 前日 short_ma={s1:.2f} long_ma={l1:.2f}, 当日 short_ma={s0:.2f} long_ma={l0:.2f}")
    return "无"
