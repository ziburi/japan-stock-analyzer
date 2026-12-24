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


def _tokyo_date(index_value):
    timestamp = pd.Timestamp(index_value)
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("Asia/Tokyo")
    return timestamp.date()


def _completed_daily_closes(close):
    """取引中に更新中の日足を除き、確定した終値だけを返す。"""
    if close.empty:
        return close

    now_jst = pd.Timestamp.now(tz=ZoneInfo("Asia/Tokyo"))
    if _tokyo_date(close.index[-1]) == now_jst.date() and (
        now_jst.hour < 15 or (now_jst.hour == 15 and now_jst.minute < 30)
    ):
        return close.iloc[:-1]
    return close


def get_sector_data(sector_name):
    """確定した日足終値を取得し、引け後は当日分足終値で補完する。"""
    columns = ["ticker", "name", "price", "price_date", "change_amount", "change_pct", "weekly_avg"]
    if sector_name not in SECTORS:
        return pd.DataFrame(columns=columns)

    rows = []
    for ticker in SECTORS[sector_name]:
        row = {
            "ticker": ticker,
            "name": SYMBOL_NAMES.get(ticker, ticker),
            "price": np.nan,
            "price_date": None,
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
                price_date = _tokyo_date(close.index[-1])
                previous = float(close.iloc[-2]) if len(close) >= 2 else np.nan
                weekly_values = close.tail(5).tolist()

                # Yahooの日足反映が遅れる場合、引け後の当日最終分足で補完する。
                now_jst = pd.Timestamp.now(tz=ZoneInfo("Asia/Tokyo"))
                if now_jst.hour > 15 or (now_jst.hour == 15 and now_jst.minute >= 30):
                    try:
                        minute = yf.download(
                            ticker, period="1d", interval="1m", progress=False,
                            auto_adjust=False, prepost=False, threads=False,
                        )
                        minute_close = _close_series(minute)
                        if not minute_close.empty and _tokyo_date(minute_close.index[-1]) == now_jst.date():
                            if price_date < now_jst.date():
                                previous = current
                                weekly_values = close.tail(4).tolist()
                            current = float(minute_close.iloc[-1])
                            price_date = now_jst.date()
                            weekly_values.append(current)
                    except Exception as exc:
                        print(f"intraday yfinance error for {ticker}: {exc}")

                row["price"] = current
                row["price_date"] = price_date.isoformat()
                row["weekly_avg"] = float(np.mean(weekly_values[-5:]))
                if pd.notna(previous):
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

