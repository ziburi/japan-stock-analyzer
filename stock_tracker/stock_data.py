import yfinance as yf
import pandas as pd
from config import SECTORS, SYMBOL_NAMES

def get_stock_data(ticker_symbol):
    """
    指定されたティッカーシンボルから株価情報を取得する。
    """
    try:
        ticker = yf.Ticker(ticker_symbol)
        info = ticker.info
        
        # 現在の価格、前日比、時価総額を取得
        current_price = info.get("currentPrice")
        previous_close = info.get("previousClose")
        market_cap = info.get("marketCap", 0)
        
        # 前日比の計算
        change_pct = 0
        if current_price and previous_close:
            change_pct = ((current_price - previous_close) / previous_close) * 100
            
        return {
            "ticker": ticker_symbol,
            "name": SYMBOL_NAMES.get(ticker_symbol, ticker_symbol),
            "price": current_price if current_price else previous_close,
            "change_pct": change_pct,
            "market_cap": market_cap
        }
    except Exception as e:
        print(f"Error fetching {ticker_symbol}: {e}")
        return None

def get_sector_data(sector_name):
    """
    セクター名に基づいて、そのセクターの全銘柄データを取得する。
    """
    if sector_name not in SECTORS:
        return None
    
    tickers = SECTORS[sector_name]
    results = []
    for ticker in tickers:
        data = get_stock_data(ticker)
        if data:
            results.append(data)
            
    return pd.DataFrame(results)
