import json
import os
from datetime import datetime
import pandas as pd
import yfinance as yf

def run_simulation():
    print("Fetching USD/JPY data...")
    ticker = "USDJPY=X"
    df = yf.download(ticker, period="2y", interval="1d", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    df = df.dropna().copy()
    df.index = pd.to_datetime(df.index)
    
    # テクニカル指標の計算
    df['SMA200'] = df['Close'].rolling(window=200).mean()
    df['High20'] = df['Close'].shift(1).rolling(window=20).max()
    
    # ATR (Average True Range) の計算
    high_low = df['High'] - df['Low']
    high_close = (df['High'] - df['Close'].shift(1)).abs()
    low_close = (df['Low'] - df['Close'].shift(1)).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['ATR'] = true_range.rolling(window=14).mean()
    
    position = 0  # 0: ノーポジション, 1: ロング
    entry_price = 0.0
    highest_price = 0.0
    
    candlestick_data = []
    markers = []
    trades = []
    
    for i in range(len(df)):
        date_str = df.index[i].strftime('%Y-%m-%d')
        row = df.iloc[i]
        close = float(row['Close'])
        high = float(row['High'])
        low = float(row['Low'])
        open_p = float(row['Open'])
        sma200 = float(row['SMA200']) if pd.notna(row['SMA200']) else None
        high20 = float(row['High20']) if pd.notna(row['High20']) else None
        atr = float(row['ATR']) if pd.notna(row['ATR']) else None
        
        c_item = {
            "time": date_str,
            "open": round(open_p, 3),
            "high": round(high, 3),
            "low": round(low, 3),
            "close": round(close, 3)
        }
        if sma200:
            c_item["sma200"] = round(sma200, 3)
        candlestick_data.append(c_item)
        
        if sma200 is None or high20 is None or atr is None:
            continue
            
        if position == 1:
            if high > highest_price:
                highest_price = high
            
            stop_price = highest_price - (3.0 * atr)
            
            if low <= stop_price:
                exit_price = stop_price - 0.05
                pnl = exit_price - entry_price
                trades.append({"entry_date": entry_date, "exit_date": date_str, "pnl": round(pnl, 3)})
                
                markers.append({
                    "time": date_str,
                    "position": "aboveBar",
                    "color": "#ef5350",
                    "shape": "arrowDown",
                    "text": f"SELL ({exit_price:.2f})"
                })
                position = 0
                
        elif position == 0:
            if close > sma200 and close >= high20:
                entry_price = close + 0.05
                entry_date = date_str
                highest_price = high
                position = 1
                
                markers.append({
                    "time": date_str,
                    "position": "belowBar",
                    "color": "#26a69a",
                    "shape": "arrowUp",
                    "text": f"BUY ({entry_price:.2f})"
                })

    output_dir = "docs/data"
    os.makedirs(output_dir, exist_ok=True)
    
    output_data = {
        "strategy": "fx_mom_v1",
        "updated_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "candlestick": candlestick_data,
        "markers": markers,
        "trades": trades
    }
    
    output_path = os.path.join(output_dir, "fx_paper_trade.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
        
    print(f"Simulation completed! Saved to {output_path} ({len(trades)} trades recorded).")

if __name__ == "__main__":
    run_simulation()
