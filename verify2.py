import sys; sys.path.insert(0, r"C:\Users\123\Documents\Codex\2026-06-01\a")
from AQuant.data import DataFetcher, DataCleaner
from AQuant.strategy import get_strategy
from AQuant.backtest import BacktestEngine, ReportGenerator
from AQuant.indicators import compute_all

out = r"C:\Users\123\Documents\Codex\2026-06-01\a\verify_result.txt"
with open(out, "w", encoding="utf-8") as f:
    try:
        df = DataFetcher.stock_daily("600519", start="20240101", end="20260601")
        df = DataCleaner.clean(df)
        df = DataCleaner.add_returns(df)
        f.write(f"Data: {len(df)} rows\n")
        
        # Check indicators
        df2 = compute_all(df)
        sig_cols = [c for c in df2.columns if c not in df.columns]
        f.write(f"Indicators added: {len(sig_cols)}\n")
        
        # Test all strategies
        for sn in ["ma_cross", "macd", "mean_rev", "momentum"]:
            s = get_strategy(sn)
            e = BacktestEngine(s, initial_capital=100000)
            r = e.run(df)
            rep = ReportGenerator.generate(r)
            f.write(f"{sn}: return={rep['总收益率']}, sharpe={rep['夏普比率']}, trades={rep['交易次数']}\n")
        
        f.write("DONE\n")
    except Exception as ex:
        import traceback
        f.write(f"FAIL: {ex}\n{traceback.format_exc()}")
