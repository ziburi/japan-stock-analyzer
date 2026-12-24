import numpy as np
import pandas as pd
import yfinance as yf

from config import SECTORS, SYMBOL_NAMES


def get_sector_data(sector_name):
    """指定セクターの銘柄についてYahoo Financeから日足データを取得する。"""
    if sector_name not in SECTORS:
        return pd.DataFrame(columns=["ticker", "name", "price", "change_amount", "change_pct", "weekly_avg"])

    rows = []
    for ticker in SECTORS[sector_name]:
        row = {
            "ticker": ticker,
            "name": SYMBOL_NAMES.get(ticker, ticker),
            "price": np.nan,
            "change_amount": np.nan,
            "change_pct": np.nan,
            "weekly_avg": np.nan,
        }
        try:
            history = yf.download(ticker, period="1mo", interval="1d", progress=False,
                                  auto_adjust=False, threads=False)
            if not history.empty and "Close" in history:
                close = history["Close"]
                # yfinanceのバージョンや複数ティッカー形式によるDataFrame化に対応
                if isinstance(close, pd.DataFrame):
                    close = close.iloc[:, 0]
                close = pd.to_numeric(close, errors="coerce").dropna()

                if not close.empty:
                    current = float(close.iloc[-1])
                    row["price"] = current
                    row["weekly_avg"] = float(close.tail(5).mean())
                    if len(close) >= 2:
                        previous = float(close.iloc[-2])
                        change = current - previous
                        row["change_amount"] = change
                        row["change_pct"] = (change / previous * 100) if previous else np.nan
                    else:
                        row["change_amount"] = 0.0
                        row["change_pct"] = 0.0
        except Exception as exc:
            print(f"yfinance error for {ticker}: {exc}")
        rows.append(row)

    return pd.DataFrame(rows, columns=["ticker", "name", "price", "change_amount", "change_pct", "weekly_avg"])
