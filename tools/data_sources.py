"""数据源封装：财报（AKShare 真实数据）+ 研报（AKShare 东方财富，失败则 mock）。"""
import akshare as ak
from dotenv import load_dotenv
from datetime import datetime, timedelta

load_dotenv()


def _to_float(x, default=0.0):
    try:
        return float(x) if x is not None and str(x).strip() not in ("", "nan", "None") else default
    except (TypeError, ValueError):
        return default


def get_financials(symbol: str) -> dict:
    """获取指定股票财务数据。优先 AKShare 新浪财报，失败则返回 mock。"""
    symbol = symbol.strip()
    try:
        # 利润表：取最近一期
        df_income = ak.stock_financial_report_sina(stock=symbol, symbol="利润表")
        if df_income is None or df_income.empty:
            print(f"[data_sources] get_financials({symbol}): 利润表为空，走 mock")
            return _mock_financials(symbol)
        if "报表日期" in df_income.columns:
            df_income = df_income.sort_values("报表日期", ascending=False)
        row = df_income.iloc[0]
        # 列名以新浪为准，常见：报表日期、营业收入、净利润、基本每股收益 等
        revenue = _to_float(row.get("营业收入") or row.get("营业总收入"))
        net_income = _to_float(row.get("净利润") or row.get("归属于母公司所有者的净利润"))
        eps_raw = _to_float(row.get("基本每股收益") or row.get("每股收益"))
        report_date = str(row.get("报表日期", ""))
        # 市盈率需用“年度”每股收益：年报直接用，季报/中报/三季报按累计年化
        if eps_raw and report_date:
            if "-12-31" in report_date or report_date.endswith("1231"):
                eps = eps_raw
            elif "-09-30" in report_date or report_date.endswith("0930"):
                eps = eps_raw * (4 / 3)  # 三季报累计年化
            elif "-06-30" in report_date or report_date.endswith("0630"):
                eps = eps_raw * 2  # 中报累计年化
            elif "-03-31" in report_date or report_date.endswith("0331"):
                eps = eps_raw * 4  # 一季报年化
            else:
                eps = eps_raw
        else:
            eps = eps_raw

        # 资产负债表：每股净资产 或 归属母公司股东权益/总股本
        df_balance = ak.stock_financial_report_sina(stock=symbol, symbol="资产负债表")
        bps = default_bps = 0.0
        if df_balance is not None and not df_balance.empty:
            rb = df_balance.iloc[0]
            # 每股净资产：只用“每股净资产”列；总权益不能当 bps，否则 PB=股价/总权益≈0
            bps = _to_float(rb.get("每股净资产"), 0.0)
            if bps == 0.0 and "归属于母公司股东权益合计" in rb and "总股本" in rb:
                bps = _to_float(rb["归属于母公司股东权益合计"]) / max(_to_float(rb["总股本"]), 1e-6)

        out = {
            "symbol": symbol,
            "name": row.get("报表日期", symbol),
            "revenue": revenue,
            "net_income": net_income,
            "eps": eps,
            "bps": bps if bps else default_bps,
        }
        print(f"[data_sources] get_financials({symbol}): 真实数据 | revenue={revenue:.0f}, net_income={net_income:.0f}, eps={eps}, bps={bps if bps else default_bps}")
        return out
    except Exception as e:
        print(f"[data_sources] get_financials({symbol}): 异常 {e!r}，走 mock")
        return _mock_financials(symbol)


def _mock_financials(symbol: str) -> dict:
    """AKShare 失败时的 mock。"""
    print(f"[data_sources] _mock_financials({symbol}): 使用 mock 财报")
    if symbol == "600519":
        return {"symbol": "600519", "name": "贵州茅台", "revenue": 1476e8, "net_income": 747e8, "eps": 59.49, "bps": 178.21}
    if symbol == "000858":
        return {"symbol": "000858", "name": "五粮液", "revenue": 832e8, "net_income": 302e8, "eps": 7.79, "bps": 28.15}
    return {"symbol": symbol, "name": f"股票{symbol}", "revenue": 100e8, "net_income": 10e8, "eps": 1.0, "bps": 10.0}


def _get_reports_akshare(symbol: str) -> list[dict] | None:
    """用 AKShare 东方财富个股研报，免费无需 token。返回 None 表示失败。"""
    symbol = symbol.strip()
    try:
        df = ak.stock_research_report_em(symbol=symbol)
        if df is None or df.empty:
            return None
        out = []
        # 兼容不同版本列名：东方财富接口常见为 标题/机构/日期/研报链接 等
        cols = df.columns.tolist()
        title_col = next((c for c in ["标题", "研报标题", "报告名称"] if c in cols), cols[0] if cols else None)
        org_col = next((c for c in ["机构", "研报机构", "研究员"] if c in cols), None)
        date_col = next((c for c in ["日期", "研报日期", "报告日期"] if c in cols), None)
        link_col = next((c for c in ["研报链接", "链接", "报告链接"] if c in cols), None)
        for _, row in df.head(10).iterrows():
            title = str(row.get(title_col, "")) if title_col else ""
            org = str(row.get(org_col, "")) if org_col else ""
            date_str = str(row.get(date_col, "")) if date_col else ""
            summary = f"{org} | {date_str}".strip(" |") if (org or date_str) else (title[:80] if title else "")
            link = str(row.get(link_col, "")) if link_col else ""
            out.append({"title": title or "无标题", "summary": summary or title[:80] or "东方财富研报", "link": link or ""})
        print(f"[data_sources] _get_reports_akshare({symbol}): 真实研报 {len(out)} 条")
        return out
    except Exception as e:
        print(f"[data_sources] _get_reports_akshare({symbol}): 异常 {e!r}")
        return None


def _mock_reports(symbol: str, report_type: str) -> list[dict]:
    """研报接口失败时返回 mock。"""
    if report_type == "annual":
        return [
            {"title": f"{symbol} 年报摘要", "summary": "报告期营收与净利润同比正增长。", "link": ""},
            {"title": f"{symbol} 上年度年报", "summary": "全年业绩符合预期。", "link": ""},
        ]
    return [
        {"title": f"{symbol} 研报摘要", "summary": "机构维持推荐评级。", "link": ""},
    ]


def get_reports(symbol: str, report_type: str) -> list[dict]:
    """研报：AKShare 东方财富，失败则 mock。"""
    symbol = symbol.strip()
    akshare_result = _get_reports_akshare(symbol)
    if akshare_result:
        return akshare_result
    print(f"[data_sources] get_reports({symbol}): AKShare 无数据，走 mock")
    return _mock_reports(symbol, report_type)


def get_stock_prices(symbol: str, count: int = 60) -> list[float] | None:
    """
    获取指定股票最近 count 个交易日的收盘价（由旧到新）。
    使用 AKShare 日线行情，失败返回 None。
    """
    symbol = symbol.strip()
    if not symbol:
        print("[data_sources] get_stock_prices: symbol 为空")
        return None
    try:
        end = datetime.now()
        start = end - timedelta(days=count + 30)
        start_str = start.strftime("%Y%m%d")
        end_str = end.strftime("%Y%m%d")
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start_str, end_date=end_str, adjust="")
        if df is None or df.empty or "收盘" not in df.columns:
            print(f"[data_sources] get_stock_prices({symbol}): 日线为空或无收盘列")
            return None
        closes = df["收盘"].astype(float).tolist()
        result = closes[-count:] if len(closes) > count else closes
        last_price = result[-1] if result else None
        print(f"[data_sources] get_stock_prices({symbol}): 真实行情 {len(result)} 条, 最新价={last_price}")
        return result
    except Exception as e:
        print(f"[data_sources] get_stock_prices({symbol}): 异常 {e!r}")
        return None