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


def get_sector_data(sector_name):
    """指定セクターの日足・最新分足データをYahoo Financeから取得する。"""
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
            daily_close = _close_series(daily)

            if not daily_close.empty:
                previous = float(daily_close.iloc[-2]) if len(daily_close) >= 2 else np.nan
                row["price"] = float(daily_close.iloc[-1])
                row["weekly_avg"] = float(daily_close.tail(5).mean())

                # 日足は場中に前日終値のままになることがあるため、最新の分足を優先する。
                try:
                    minute = yf.download(
                        ticker, period="1d", interval="1m", progress=False,
                        auto_adjust=False, prepost=False, threads=False,
                    )
                    minute_close = _close_series(minute)
                    if not minute_close.empty:
                        row["price"] = float(minute_close.iloc[-1])
                except Exception as exc:
                    print(f"intraday yfinance error for {ticker}: {exc}")

                current = row["price"]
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
