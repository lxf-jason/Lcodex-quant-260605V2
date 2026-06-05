import sys; sys.path.insert(0, r"C:\Users\123\Documents\Codex\2026-06-01\a")
from AQuant.data import DataFetcher, DataCleaner
from AQuant.strategy import get_strategy
from AQuant.backtest import BacktestEngine, ReportGenerator

out = r"C:\Users\123\Documents\Codex\2026-06-01\a\verify_result.txt"
with open(out, "w", encoding="utf-8") as f:
    df = DataFetcher.stock_daily("600519", start="20240101", end="20260601")
    df = DataCleaner.clean(df)
    df = DataCleaner.add_returns(df)
    f.write(f"Data: {len(df)} rows, price {df['close'].min():.0f}~{df['close'].max():.0f}\n\n")
    
    for sn in ["macd", "ma_cross", "momentum", "mean_rev"]:
        s = get_strategy(sn)
        e = BacktestEngine(s, initial_capital=1_000_000)
        r = e.run(df)
        rep = ReportGenerator.generate(r)
        f.write(f"{sn}: {rep['总收益率']}, 夏普={rep['夏普比率']}, 回撤={rep['最大回撤']}, 交易={rep['交易次数']}次, 胜率={rep['胜率']}\n")
    
    f.write("\nPASS\n")
