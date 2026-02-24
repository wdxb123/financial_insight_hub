"""估值：PE、PB、DCF。优先从 AKShare 取 PE/PB，失败时再自算。"""
import akshare as ak


def _to_float(x, default=None):
    if x is None:
        return default
    try:
        s = str(x).strip()
        if s in ("", "nan", "None", "-", "--"):
            return default
        return float(s)
    except (TypeError, ValueError):
        return default


def get_pe_pb(symbol: str) -> dict[str, float | None]:
    """
    从 AKShare 获取个股 PE、PB。
    优先级：stock_zh_a_spot_em（动态市盈率+市净率）→ 东财个股信息 → 百度股市通 → 乐咕乐股。
    返回 {"pe": float|None, "pb": float|None}。注：spot_em 的 PE 为动态市盈率，非 TTM。
    """
    symbol = (symbol or "").strip()
    if not symbol:
        return {"pe": None, "pb": None}
    pe, pb = None, None

    # 0. 东方财富全市场实时行情（动态市盈率 + 市净率）
    try:
        df = ak.stock_zh_a_spot_em()
        if df is not None and not df.empty:
            code_col = "代码" if "代码" in df.columns else df.columns[0]
            row = df[df[code_col].astype(str).str.strip() == symbol]
            if not row.empty:
                row = row.iloc[0]
                # spot_em 为动态市盈率，列名多为 市盈率-动态 或 动态市盈率
                pe_col = next((c for c in ["市盈率-动态", "动态市盈率", "市盈率TTM", "市盈率", "PE"] if c in row.index), None)
                pb_col = next((c for c in ["市净率", "PB"] if c in row.index), None)
                if pe_col:
                    pe = _to_float(row.get(pe_col))
                if pb_col:
                    pb = _to_float(row.get(pb_col))
                if pe is not None or pb is not None:
                    print(f"[valuation] get_pe_pb({symbol}): spot_em PE={pe}, PB={pb}")
                    return {"pe": pe, "pb": pb}
    except Exception:
        pass

    # 1. 东方财富个股信息：项-值形式，常见有 市盈率-动态(即TTM)、市净率
    try:
        df = ak.stock_individual_info_em(symbol=symbol)
        if df is not None and not df.empty:
            # 列名可能为 item/value 或 项/值 等
            col0 = df.columns[0]
            col1 = df.columns[1] if len(df.columns) > 1 else None
            for _, row in df.iterrows():
                key = str(row[col0]).strip()
                val = _to_float(row[col1]) if col1 else None
                if "市盈率" in key and "动态" in key and pe is None:
                    pe = val
                if "市盈率" in key and "TTM" in key and pe is None:
                    pe = val
                if key in ("市盈率-动态", "市盈率(动)", "滚动市盈率") and pe is None:
                    pe = val
                if "市净率" in key and pb is None:
                    pb = val
            if pe is not None or pb is not None:
                print(f"[valuation] get_pe_pb({symbol}): 东财个股 PE={pe}, PB={pb}")
                return {"pe": pe, "pb": pb}
    except Exception:
        pass

    # 2. 百度股市通：只取 市盈率(TTM) 与新浪滚动市盈率一致
    try:
        df = ak.stock_zh_valuation_baidu(symbol=symbol)
        if df is not None and not df.empty:
            row = df.iloc[0]
            cols = row.index.tolist()
            pe_col = next((c for c in ["市盈率(TTM)", "市盈率(静)", "市盈率"] if c in cols), None)
            pb_col = next((c for c in ["市净率"] if c in cols), None)
            if pe_col:
                pe = _to_float(row.get(pe_col))
            if pb_col:
                pb = _to_float(row.get(pb_col))
            if pe is not None or pb is not None:
                print(f"[valuation] get_pe_pb({symbol}): 百度 PE(TTM)={pe}, PB={pb}")
                return {"pe": pe, "pb": pb}
    except Exception:
        pass

    # 3. 乐咕乐股：优先 pe_ttm 与新浪一致
    try:
        df = ak.stock_a_lg_indicator(symbol=symbol)
        if df is not None and not df.empty:
            row = df.iloc[-1]
            if "pe_ttm" in row.index:
                pe = _to_float(row.get("pe_ttm"))
            if pe is None and "pe" in row.index:
                pe = _to_float(row.get("pe"))
            if "pb" in row.index:
                pb = _to_float(row.get("pb"))
            if pe is not None or pb is not None:
                print(f"[valuation] get_pe_pb({symbol}): 乐咕 PE_ttm={pe}, PB={pb}")
                return {"pe": pe, "pb": pb}
    except Exception:
        pass

    print(f"[valuation] get_pe_pb({symbol}): 未获取到 PE/PB")
    return {"pe": pe, "pb": pb}


def compute_pe(symbol: str) -> float | None:
    """
    从东方财富全市场实时行情 stock_zh_a_spot_em 中按代码取该股的市盈率（动态市盈率）。
    取不到或异常时返回 None。
    """
    symbol = (symbol or "").strip()
    if not symbol:
        print(f"[valuation] compute_pe: symbol 为空，返回 None")
        return None
    try:
        df = ak.stock_zh_a_spot_em()
        if df is None or df.empty:
            print(f"[valuation] compute_pe({symbol}): spot 表为空，返回 None")
            return None
        code_col = "代码" if "代码" in df.columns else df.columns[0]
        row = df[df[code_col].astype(str).str.strip() == symbol]
        if row.empty:
            print(f"[valuation] compute_pe({symbol}): 未找到该代码，返回 None")
            return None
        row = row.iloc[0]
        # spot_em 返回动态市盈率，列名多为 市盈率-动态 / 动态市盈率
        pe_col = next((c for c in ["市盈率-动态", "动态市盈率", "市盈率TTM", "市盈率", "PE"] if c in row.index), None)
        if not pe_col:
            print(f"[valuation] compute_pe({symbol}): 无市盈率列，列名={list(row.index)}")
            return None
        pe = _to_float(row.get(pe_col))
        if pe is not None:
            pe = round(pe, 2)
        print(f"[valuation] compute_pe({symbol}): stock_zh_a_spot_em -> PE={pe}")
        return pe
    except Exception as e:
        print(f"[valuation] compute_pe({symbol}): 异常 {e!r}，返回 None")
        return None


def compute_pb(price: float, book_value: float) -> float | None:
    """
    市净率 PB = 股价 / 每股净资产（bps，元/股）。
    book_value 必须为每股净资产，不能为总权益；<= 0 时返回 None。
    """
    try:
        p, b = float(price), float(book_value)
    except (TypeError, ValueError):
        print(f"[valuation] compute_pb: 参数非数值，返回 None")
        return None
    if b <= 0:
        print(f"[valuation] compute_pb: book_value 无效 (price={p}, book_value={b})，返回 None")
        return None
    # 若 book_value 异常大（如总权益误传），PB 会接近 0
    if b > 1e10:
        print(f"[valuation] compute_pb: book_value 疑似总权益非每股，请检查数据源 bps 口径")
    pb = round(p / b, 2)
    if pb <= 0 or pb > 1e6:
        print(f"[valuation] compute_pb: 结果异常 PB={pb}，请检查 price/book_value 单位")
    print(f"[valuation] compute_pb: price={p}, book_value={b} -> PB={pb}")
    return pb


def dcf_estimate(
    free_cash_flow: list[float],
    terminal_growth: float,
    wacc: float,
) -> float | None:
    """
    两阶段 DCF：显式预测期 FCF 折现 + 永续增长终值折现到当前。
    - free_cash_flow: 各年预测 FCF（第1年、第2年…）
    - terminal_growth: 永续增长率 g（如 0.02 表示 2%）
    - wacc: 加权平均资本成本，折现率
    wacc <= terminal_growth 时终值无效，返回 None。
    """
    if not free_cash_flow or wacc <= terminal_growth:
        print(f"[valuation] dcf_estimate: 无效输入 (len(fcf)={len(free_cash_flow) if free_cash_flow else 0}, g={terminal_growth}, wacc={wacc})，返回 None")
        return None
    n = len(free_cash_flow)
    pv_fcf = 0.0
    for t, fcf in enumerate(free_cash_flow):
        pv_fcf += fcf / ((1 + wacc) ** (t + 1))
    last_fcf = free_cash_flow[-1]
    terminal_value = last_fcf * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_tv = terminal_value / ((1 + wacc) ** n)
    total = round(pv_fcf + pv_tv, 2)
    print(f"[valuation] dcf_estimate: n={n}, g={terminal_growth}, wacc={wacc} -> pv_fcf={pv_fcf:.2f}, pv_tv={pv_tv:.2f}, 估值={total}")
    return total
