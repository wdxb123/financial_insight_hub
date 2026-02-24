"""
数据源测试：拉取 AKShare 原始数据 + 封装结果，便于核对列名与数值是否正确。
在项目根执行: python -m eval.test_data_sources
可选参数: python -m eval.test_data_sources 600519 000858
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# 先关掉 data_sources 里的 print，避免刷屏（测试完可改回）
import io
import contextlib

def _silence_prints():
    return contextlib.redirect_stdout(io.StringIO())


def _section(title: str):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def test_raw_akshare(symbol: str):
    """拉取 AKShare 原始接口，打印列名与首行/末行，便于核对新浪/东财列名是否一致。"""
    import akshare as ak

    _section(f"【原始 AKShare】{symbol}")

    # 1. 利润表
    print("\n--- 利润表 stock_financial_report_sina(symbol='利润表') ---")
    try:
        df = ak.stock_financial_report_sina(stock=symbol, symbol="利润表")
        if df is None or df.empty:
            print("  返回为空")
        else:
            print("  列名:", df.columns.tolist())
            df_sorted = df.sort_values("报表日期", ascending=False) if "报表日期" in df.columns else df
            row = df_sorted.iloc[0]
            print("  最近一期(第一行) 部分字段:")
            for k in ["报表日期", "营业收入", "营业总收入", "净利润", "归属于母公司所有者的净利润", "基本每股收益", "每股收益"]:
                if k in row.index:
                    print(f"    {k}: {row[k]}")
    except Exception as e:
        print(f"  异常: {e}")

    # 2. 资产负债表（每股净资产）
    print("\n--- 资产负债表 stock_financial_report_sina(symbol='资产负债表') ---")
    try:
        df = ak.stock_financial_report_sina(stock=symbol, symbol="资产负债表")
        if df is None or df.empty:
            print("  返回为空")
        else:
            print("  列名:", df.columns.tolist())
            df_sorted = df.sort_values("报表日期", ascending=False) if "报表日期" in df.columns else df
            row = df_sorted.iloc[0]
            for k in ["报表日期", "每股净资产", "归属于母公司股东权益合计", "总股本"]:
                if k in row.index:
                    print(f"    {k}: {row[k]}")
    except Exception as e:
        print(f"  异常: {e}")

    # 3. 日线行情
    print("\n--- 日线 stock_zh_a_hist(最近约 5 个交易日) ---")
    try:
        end = datetime.now()
        start = end - timedelta(days=30)
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start.strftime("%Y%m%d"), end_date=end.strftime("%Y%m%d"), adjust="")
        if df is None or df.empty:
            print("  返回为空")
        else:
            print("  列名:", df.columns.tolist())
            print("  最近 5 行 日期+收盘:")
            print(df[["日期", "收盘"]].tail(5).to_string(index=False))
    except Exception as e:
        print(f"  异常: {e}")

    # 4. 研报
    print("\n--- 研报 stock_research_report_em ---")
    try:
        df = ak.stock_research_report_em(symbol=symbol)
        if df is None or df.empty:
            print("  返回为空")
        else:
            print("  列名:", df.columns.tolist())
            print("  前 2 行（关键列）:")
            for col in ["标题", "研报标题", "报告名称", "机构", "日期", "研报链接", "链接"]:
                if col in df.columns:
                    print(f"    含列: {col}")
            print(df.head(2).to_string())
    except Exception as e:
        print(f"  异常: {e}")


def test_raw_pe_pb(symbol: str):
    """用 stock_zh_a_spot_em 拉取全市场行情（动态市盈率+市净率），按代码取该股 PE/PB。"""
    import akshare as ak

    _section(f"【PE/PB 来自 stock_zh_a_spot_em（动态市盈率）】{symbol}")

    print("\n--- 东方财富实时行情 stock_zh_a_spot_em()，按代码筛选 ---")
    try:
        df = ak.stock_zh_a_spot_em()
        if df is None or df.empty:
            print("  返回为空")
        else:
            code_col = "代码" if "代码" in df.columns else df.columns[0]
            row = df[df[code_col].astype(str).str.strip() == symbol.strip()]
            if row.empty:
                print(f"  未找到代码 {symbol}")
            else:
                row = row.iloc[0]
                print("  列名（部分）:", [c for c in df.columns if "市盈" in c or "市净" in c or c in ("代码", "名称", "最新价")])
                for c in ["代码", "名称", "最新价", "市盈率-动态", "动态市盈率", "市盈率", "市净率"]:
                    if c in row.index:
                        print(f"    {c}: {row[c]}")
    except Exception as e:
        print(f"  异常: {e}")


def verify_get_pe_pb(symbol: str) -> dict:
    """
    用 stock_zh_a_spot_em 取该股 PE（动态市盈率）/PB 并打印。
    """
    import akshare as ak

    _section(f"【验证 PE/PB】{symbol}（stock_zh_a_spot_em，动态市盈率）")

    pe, pb = None, None
    try:
        df = ak.stock_zh_a_spot_em()
        if df is not None and not df.empty:
            code_col = "代码" if "代码" in df.columns else df.columns[0]
            row = df[df[code_col].astype(str).str.strip() == symbol.strip()]
            if not row.empty:
                row = row.iloc[0]
                pe_col = next((c for c in ["市盈率", "市盈率-动态", "动态市盈率", "PE"] if c in row.index), None)
                pb_col = next((c for c in ["市净率", "PB"] if c in row.index), None)
                if pe_col:
                    try:
                        pe = round(float(row[pe_col]), 2) if row[pe_col] not in (None, "", "-") else None
                    except (TypeError, ValueError):
                        pass
                if pb_col:
                    try:
                        pb = round(float(row[pb_col]), 2) if row[pb_col] not in (None, "", "-") else None
                    except (TypeError, ValueError):
                        pass
    except Exception as e:
        print(f"  异常: {e}")

    print(f"  PE（动态市盈率）={pe}, PB={pb}")
    print("  注：此处 PE 为动态市盈率，与页面的「市盈率TTM」可能不同。")
    return {"pe": pe, "pb": pb}


def verify_get_stock_prices(symbol: str, count: int = 5) -> bool:
    """
    验证 get_stock_prices：用 AKShare 原始日线按日期升序取最近 count 条，
    与封装结果逐条对比，一致则通过。
    """
    import akshare as ak
    from tools.data_sources import get_stock_prices

    _section(f"【验证 get_stock_prices】{symbol} count={count}")

    # 1. 原始：按日期升序，取最后 count 条
    try:
        end = datetime.now()
        start = end - timedelta(days=count + 30)
        df = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start.strftime("%Y%m%d"),
            end_date=end.strftime("%Y%m%d"),
            adjust="",
        )
        if df is None or df.empty or "收盘" not in df.columns:
            print("  原始日线为空或无收盘列，跳过验证")
            return False
        if "日期" in df.columns:
            df = df.sort_values("日期", ascending=True).reset_index(drop=True)
        df_tail = df.tail(count)
        raw_dates = df_tail["日期"].astype(str).tolist()
        raw_closes = df_tail["收盘"].astype(float).tolist()
    except Exception as e:
        print(f"  拉取原始日线异常: {e}")
        return False

    # 2. 封装结果（关掉 data_sources 内 print）
    with _silence_prints():
        wrapper_closes = get_stock_prices(symbol, count=count)

    if wrapper_closes is None:
        print("  get_stock_prices 返回 None，验证不通过")
        print("  原始最近 5 条 日期+收盘:")
        for d, c in zip(raw_dates, raw_closes):
            print(f"    {d}  {c}")
        return False

    # 3. 对比
    ok_len = len(wrapper_closes) == len(raw_closes)
    ok_values = len(wrapper_closes) == len(raw_closes) and all(
        abs(a - b) < 1e-6 for a, b in zip(wrapper_closes, raw_closes)
    )
    passed = ok_len and ok_values

    print("  原始(日期升序后取最后 count 条) 日期+收盘:")
    for d, c in zip(raw_dates, raw_closes):
        print(f"    {d}  {c}")
    print("  封装 get_stock_prices 返回的收盘价列表:")
    print(f"    {wrapper_closes}")
    print(f"  长度一致: {ok_len}, 数值一致: {ok_values} -> 验证{'通过' if passed else '不通过'}")

    return passed


def test_wrapper(symbol: str):
    """调用 data_sources 封装，打印返回值。"""
    from tools.data_sources import get_financials, get_reports, get_stock_prices

    _section(f"【封装结果】{symbol}")

    with _silence_prints():
        fin = get_financials(symbol)
        prices = get_stock_prices(symbol, count=5)
        reports = get_reports(symbol, "research")

    print("\n--- get_financials ---")
    print(fin)

    print("\n--- get_stock_prices(count=5) ---")
    print(f"  条数: {len(prices) if prices else 0}, 最近5日: {prices}")

    print("\n--- get_reports(type=research) 前 3 条 ---")
    for i, r in enumerate((reports or [])[:3]):
        print(f"  [{i+1}] title={r.get('title')}")
        print(f"       summary={r.get('summary', '')[:80]}...")
        print(f"       link={r.get('link') or '(空)'}")

    print("\n--- PE/PB（stock_zh_a_spot_em） ---")
    import akshare as ak
    pe_val, pb_val = None, None
    try:
        df = ak.stock_zh_a_spot_em()
        if df is not None and not df.empty:
            code_col = "代码" if "代码" in df.columns else df.columns[0]
            row = df[df[code_col].astype(str).str.strip() == symbol.strip()]
            if not row.empty:
                row = row.iloc[0]
                for c in ["市盈率-动态", "动态市盈率", "市盈率"]:
                    if c in row.index and row[c] not in (None, "", "-"):
                        try: pe_val = round(float(row[c]), 2); break
                        except (TypeError, ValueError): pass
                for c in ["市净率"]:
                    if c in row.index and row[c] not in (None, "", "-"):
                        try: pb_val = round(float(row[c]), 2); break
                        except (TypeError, ValueError): pass
    except Exception:
        pass
    print(f"  PE={pe_val}, PB={pb_val}")


def main():
    symbols = sys.argv[1:] if len(sys.argv) > 1 else ["600519", "000858"]
    for sym in symbols:
        test_raw_akshare(sym)
        test_raw_pe_pb(sym)
        verify_get_pe_pb(sym)
        verify_get_stock_prices(sym, count=5)
        test_wrapper(sym)
    print("\n" + "=" * 60)
    print("对照说明: 上面【原始 AKShare】的列名与数值，可与新浪财经/东方财富网页核对；")
    print("PE 来自 spot_em 为动态市盈率；若页面对照请区分「动态」与「TTM」。")
    print("=" * 60)


if __name__ == "__main__":
    main()
