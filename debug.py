import sys; sys.path.insert(0, r"C:\Users\123\Documents\Codex\2026-06-01\a")
from AQuant.data import DataFetcher, DataCleaner
from AQuant.strategy import get_strategy
from AQuant.indicators import compute_all
import pandas as pd

out = r"C:\Users\123\Documents\Codex\2026-06-01\a\debug_result.txt"
with open(out, "w", encoding="utf-8") as f:
    df = DataFetcher.stock_daily("600519", start="20240101", end="20260601")
    df = DataCleaner.clean(df)
    df = DataCleaner.add_returns(df)
    
    # Test ma_cross directly
    df2 = compute_all(df)
    s = get_strategy("ma_cross", {"fast": 5, "slow": 20})
    df3 = s.generate_signals(df2)
    
    f.write(f"Signal counts: {df3['signal'].value_counts().to_dict()}\n")
    f.write(f"Signal sum: {df3['signal'].sum()}\n")
    f.write(f"NaN rows: {df3['signal'].isna().sum()}\n")
    
    # Check if ma5 and ma20 exist and have values
    if "ma5" in df3.columns:
        f.write(f"ma5 non-null: {df3['ma5'].notna().sum()}\n")
    if "ma20" in df3.columns:
        f.write(f"ma20 non-null: {df3['ma20'].notna().sum()}\n")
    
    # Check cross conditions
    f.write(f"\nLast 10 rows:\n")
    for col in ["date", "close", "signal"]:
        if col in df3.columns:
            vals = df3[col].tail(10).tolist()
            f.write(f"  {col}: {vals}\n")
    
    # Check for buy/sell signal rows
    buys = df3[df3["signal"] == 1]
    sells = df3[df3["signal"] == -1]
    f.write(f"\nBuy rows: {len(buys)}, Sell rows: {len(sells)}\n")
