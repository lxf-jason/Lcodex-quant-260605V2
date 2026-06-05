"""AQuant - A股量化交易系统 主入口"""

import sys
import os

# 确保项目根目录在 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import argparse
import pandas as pd
from datetime import datetime

from AQuant.config import OUTPUT_DIR, INITIAL_CAPITAL, DEFAULT_START_DATE, DEFAULT_END_DATE
from AQuant.data import DataFetcher, DataCleaner, DataCache
from AQuant.strategy import get_strategy, list_strategies
from AQuant.backtest import BacktestEngine, ReportGenerator
from AQuant.utils.helpers import log


def cmd_list_strategies():
    """列出所有可用策略"""
    print("\n可用的A股量化策略：")
    print("-" * 50)
    for name, desc in list_strategies().items():
        print(f"  {name:12s} - {desc}")
    print("-" * 50)


def cmd_download(args):
    """下载股票历史数据"""
    log(f"下载 {args.code} 数据...")
    end = args.end or datetime.now().strftime("%Y%m%d")
    df = DataFetcher.stock_daily(args.code, start=args.start, end=end)
    df = DataCleaner.clean(df)
    df = DataCleaner.add_returns(df)

    cache = DataCache()
    cache.save(df, args.code, args.start, end)

    out_path = os.path.join(OUTPUT_DIR, f"{args.code}_{args.start}_{end}.csv")
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    log(f"数据已保存: {out_path}, 共 {len(df)} 条")
    print(df.tail(10).to_string())


def cmd_backtest(args):
    """执行回测"""
    log(f"加载策略: {args.strategy}")
    strategy = get_strategy(args.strategy, args.params)
    print(strategy)

    end = args.end or datetime.now().strftime("%Y%m%d")
    cache = DataCache()
    df = cache.load(args.code, args.start, end)

    if df is None:
        log("缓存未命中，从网络获取...")
        df = DataFetcher.stock_daily(args.code, start=args.start, end=end)
        df = DataCleaner.clean(df)
        df = DataCleaner.add_returns(df)
        cache.save(df, args.code, args.start, end)

    log(f"数据加载完成: {len(df)} 行")

    engine = BacktestEngine(strategy, initial_capital=args.capital)
    results = engine.run(df)
    report = ReportGenerator.generate(results)

    print("\n" + "=" * 50)
    print("  回测绩效报告")
    print("=" * 50)
    for k, v in report.items():
        if k != "收益走势":
            print(f"  {k}: {v}")
    print("-" * 50)

    trades = results["trades"]
    if not trades.empty:
        print("\n交易明细:")
        print(trades.to_string(index=False))

    equity = report.get("收益走势")
    if equity is not None:
        out_csv = os.path.join(OUTPUT_DIR, f"backtest_{args.code}_{args.strategy}.csv")
        equity.to_csv(out_csv, index=False, encoding="utf-8-sig")
        log(f"权益曲线已保存: {out_csv}")


def cmd_scan(args):
    """批量扫描股票"""
    log(f"扫描股票池: {args.codes}")
    codes = [c.strip() for c in args.codes.split(",")]
    end = args.end or datetime.now().strftime("%Y%m%d")

    strategy = get_strategy(args.strategy, args.params)
    engine = BacktestEngine(strategy, initial_capital=args.capital)

    results_list = []
    for code in codes:
        try:
            df = DataFetcher.stock_daily(code, start=args.start, end=end)
            df = DataCleaner.clean(df)
            df = DataCleaner.add_returns(df)
            res = engine.run(df)
            report = ReportGenerator.generate(res)
            results_list.append({"code": code, **{k: v for k, v in report.items() if k != "收益走势"}})
            log(f"  {code}: {report['总收益率']}, 夏普 {report['夏普比率']}")
        except Exception as e:
            log(f"  {code} 失败: {e}", "WARN")

    if results_list:
        result_df = pd.DataFrame(results_list)
        print("\n批量回测结果:")
        cols = ["code", "总收益率", "夏普比率", "最大回撤", "胜率"]
        print(result_df[[c for c in cols if c in result_df.columns]].to_string(index=False))


def parse_params(param_str):
    """解析策略参数, 如 fast=10,slow=30"""
    params = {}
    if param_str:
        for item in param_str.split(","):
            if "=" in item:
                k, v = item.split("=", 1)
                k, v = k.strip(), v.strip()
                try:
                    params[k] = float(v) if "." in v else int(v)
                except ValueError:
                    params[k] = v
    return params


def main():
    parser = argparse.ArgumentParser(
        description="Lcodex量化V1.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python main.py list
  python main.py backtest --code 600519 --strategy macd
  python main.py backtest --code 000001 --strategy ma_cross --params "fast=10,slow=30"
  python main.py scan --codes "600519,000858,000001" --strategy mean_rev
  python main.py download --code 600519 --start 20200101
        """,
    )

    sub = parser.add_subparsers(dest="command", help="子命令")

    sub.add_parser("list", help="列出所有可用策略")

    p = sub.add_parser("download", help="下载股票历史数据")
    p.add_argument("--code", required=True, help="股票代码")
    p.add_argument("--start", default=DEFAULT_START_DATE, help="起始日期 YYYYMMDD")
    p.add_argument("--end", help="结束日期 YYYYMMDD")

    p = sub.add_parser("backtest", help="单股回测")
    p.add_argument("--code", required=True, help="股票代码")
    p.add_argument("--strategy", default="macd", help="策略名称")
    p.add_argument("--start", default=DEFAULT_START_DATE, help="起始日期")
    p.add_argument("--end", help="结束日期")
    p.add_argument("--params", help="策略参数, 如 fast=10,slow=30")
    p.add_argument("--capital", type=float, default=INITIAL_CAPITAL, help="初始资金")

    p = sub.add_parser("scan", help="批量扫描多只股票")
    p.add_argument("--codes", required=True, help="股票代码,逗号分隔")
    p.add_argument("--strategy", default="macd", help="策略名称")
    p.add_argument("--start", default=DEFAULT_START_DATE, help="起始日期")
    p.add_argument("--end", help="结束日期")
    p.add_argument("--params", help="策略参数")
    p.add_argument("--capital", type=float, default=INITIAL_CAPITAL, help="初始资金")

    args = parser.parse_args()

    if args.command == "list":
        cmd_list_strategies()
    elif args.command == "download":
        cmd_download(args)
    elif args.command == "backtest":
        args.params = parse_params(getattr(args, "params", None))
        cmd_backtest(args)
    elif args.command == "scan":
        args.params = parse_params(getattr(args, "params", None))
        cmd_scan(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
