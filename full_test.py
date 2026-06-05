import sys, os, traceback
sys.path.insert(0, r"C:\Users\123\Documents\Codex\2026-06-01\a")

out = r"C:\Users\123\Documents\Codex\2026-06-01\a\full_test_result.txt"
errors = []
with open(out, "w", encoding="utf-8") as f:
    f.write("="*60 + "\n")
    f.write("  AQuant 全系统检查\n")
    f.write("="*60 + "\n\n")

    # 1. 语法检查所有模块
    f.write("[1/5] 模块导入检查\n")
    modules = [
        "AQuant.config",
        "AQuant.utils.helpers",
        "AQuant.data.cleaner",
        "AQuant.data.cache",
        "AQuant.data.fetcher",
        "AQuant.data",
        "AQuant.indicators.trend",
        "AQuant.indicators.momentum",
        "AQuant.indicators.volatility",
        "AQuant.indicators.volume",
        "AQuant.indicators.composite",
        "AQuant.indicators",
        "AQuant.strategy.base",
        "AQuant.strategy.ma_cross",
        "AQuant.strategy.macd_strategy",
        "AQuant.strategy.mean_reversion",
        "AQuant.strategy.momentum_break",
        "AQuant.strategy",
        "AQuant.backtest.risk",
        "AQuant.backtest.engine",
        "AQuant.backtest.report",
        "AQuant.backtest",
        "AQuant",
    ]
    for mod in modules:
        try:
            __import__(mod)
            f.write(f"  OK  {mod}\n")
        except Exception as e:
            f.write(f"  FAIL {mod}: {e}\n")
            errors.append(f"import {mod}: {e}")

    # 2. 数据获取测试
    f.write("\n[2/5] 数据获取测试 (6只股票)\n")
    from AQuant.data import DataFetcher, DataCleaner
    test_codes = [
        ("600519", "贵州茅台", "20240601", "20260601"),
        ("002594", "比亚迪", "20240601", "20260601"),
        ("300750", "宁德时代", "20240601", "20260601"),
        ("601318", "中国平安", "20240601", "20260601"),
        ("000858", "五粮液", "20240601", "20260601"),
        ("688981", "中芯国际", "20240601", "20260601"),
    ]
    for code, name, start, end in test_codes:
        try:
            df = DataFetcher.stock_daily(code, start=start, end=end)
            df = DataCleaner.clean(df)
            df = DataCleaner.add_returns(df)
            f.write(f"  OK  {code} {name}: {len(df)}条, {df.close.min():.0f}~{df.close.max():.0f}\n")
        except Exception as e:
            f.write(f"  FAIL {code} {name}: {e}\n")
            errors.append(f"data {code}: {e}")

    # 3. 策略信号生成测试
    f.write("\n[3/5] 策略信号生成测试\n")
    from AQuant.indicators import compute_all
    from AQuant.strategy import get_strategy
    # Use 600519 data for strategy test
    df = DataFetcher.stock_daily("600519", start="20240101", end="20260601")
    df = DataCleaner.clean(df)
    df = DataCleaner.add_returns(df)
    df_ind = compute_all(df)
    
    for sn in ["ma_cross", "macd", "mean_rev", "momentum"]:
        try:
            s = get_strategy(sn)
            df_sig = s.generate_signals(df_ind.copy())
            buy = (df_sig["signal"] == 1).sum()
            sell = (df_sig["signal"] == -1).sum()
            f.write(f"  OK  {sn}: {buy} buy, {sell} sell\n")
        except Exception as e:
            f.write(f"  FAIL {sn}: {e}\n")
            errors.append(f"signal {sn}: {e}")

    # 4. 回测测试
    f.write("\n[4/5] 回测测试 (4策略)\n")
    from AQuant.backtest import BacktestEngine, ReportGenerator
    for sn in ["ma_cross", "macd", "mean_rev", "momentum"]:
        try:
            s = get_strategy(sn)
            e = BacktestEngine(s, initial_capital=1_000_000)
            r = e.run(df)
            rep = ReportGenerator.generate(r)
            f.write(f"  OK  {sn}: 收益={rep['总收益率']}, 夏普={rep['夏普比率']}, 交易={rep['交易次数']}次\n")
        except Exception as e:
            f.write(f"  FAIL {sn}: {e}\n")
            errors.append(f"backtest {sn}: {e}")

    # 5. 报告完整性检查
    f.write("\n[5/5] 报告字段完整性\n")
    s = get_strategy("macd")
    e = BacktestEngine(s, initial_capital=1_000_000)
    r = e.run(df)
    rep = ReportGenerator.generate(r)
    required = ["初始资金","最终资产","总收益率","年化收益率","夏普比率","最大回撤","Calmar比率","交易次数","胜率","平均盈利","平均亏损","回测天数"]
    for key in required:
        if key in rep:
            f.write(f"  OK  {key}: {rep[key]}\n")
        else:
            f.write(f"  MISS {key}\n")
            errors.append(f"report missing {key}")

    # Summary
    f.write("\n" + "="*60 + "\n")
    if errors:
        f.write(f"  FAIL: {len(errors)} 个问题\n")
        for e in errors:
            f.write(f"    - {e}\n")
    else:
        f.write("  ALL PASS - 系统完好\n")
    f.write("="*60 + "\n")
