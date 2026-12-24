from datetime import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yfinance as yf

from config import SECTORS, SYMBOL_NAMES


def _close_series(history):
    """yfinanceの列形式差を吸収してCloseの数値系列を返す。"""
    if history is None or history.empty or "Close" not in history:
        return pd.Series(dtype="float64")
    close = history["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    return pd.to_numeric(close, errors="coerce").dropna()


def _completed_daily_closes(close):
    """取引中に更新中の日足を除き、確定した終値だけを返す。"""
    if close.empty:
        return close

    now_jst = pd.Timestamp.now(tz=ZoneInfo("Asia/Tokyo"))
    last_date = pd.Timestamp(close.index[-1])
    if last_date.tzinfo is not None:
        last_date = last_date.tz_convert("Asia/Tokyo")

    # 東証の大引け後にデータが揃うまで数分待ってから当日分を採用する。
    if last_date.date() == now_jst.date() and (now_jst.hour < 15 or (now_jst.hour == 15 and now_jst.minute < 35)):
        return close.iloc[:-1]
    return close


def get_sector_data(sector_name):
    """指定セクターの確定した日足終値をYahoo Financeから取得する。"""
    columns = ["ticker", "name", "price", "change_amount", "change_pct", "weekly_avg"]
    if sector_name not in SECTORS:
        return pd.DataFrame(columns=columns)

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
            daily = yf.download(
                ticker, period="1mo", interval="1d", progress=False,
                auto_adjust=False, threads=False,
            )
            close = _completed_daily_closes(_close_series(daily))

            if not close.empty:
                current = float(close.iloc[-1])
                row["price"] = current
                row["weekly_avg"] = float(close.tail(5).mean())
                if len(close) >= 2:
                    previous = float(close.iloc[-2])
                    change = current - previous
                    row["change_amount"] = change
                    row["change_pct"] = change / previous * 100 if previous else np.nan
                else:
                    row["change_amount"] = 0.0
                    row["change_pct"] = 0.0
        except Exception as exc:
            print(f"yfinance error for {ticker}: {exc}")
        rows.append(row)

    return pd.DataFrame(rows, columns=columns)


