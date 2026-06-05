# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

from AQuant.config import INITIAL_CAPITAL, DEFAULT_START_DATE
from AQuant.data import DataFetcher, DataCleaner, DataCache
from AQuant.strategy import get_strategy, list_strategies
from AQuant.backtest import BacktestEngine, ReportGenerator
from AQuant.indicators import compute_all

# ==================== 页面配置 ====================
st.set_page_config(page_title="Lcodex量化260605V2.0", page_icon="📈", layout="wide", initial_sidebar_state="expanded")

# ==================== 策略说明 ====================
STRATEGY_PLAIN = {
    "ma_cross": ("双均线策略", "当短期价格突破长期价格时买入，反之卖出。简单直观，适合新手。", "🟢"),
    "macd": ("MACD趋势策略", "利用MACD金叉买入，配合RSI避免追高。经典趋势跟踪。", "🟡"),
    "mean_rev": ("均值回归策略", "价格跌到下轨时买入，回到中轨时卖出。震荡市场专用。", "🟡"),
    "momentum": ("动量突破策略", "价格突破前期高点且放量时追涨买入。高风险高回报。", "🔴"),
    "rsi": ("RSI超买超卖", "价格跌过头时买入，涨过头时卖出。适合震荡行情。", "🟡"),
    "kdj": ("KDJ随机指标", "捕捉短期转折点，低位金叉买入。灵敏但信号较多。", "🔴"),
    "bollinger": ("布林带策略", "价格触及下轨买入，触及上轨卖出。适合震荡市场。", "🟡"),
    "triple_ma": ("三均线策略", "短中长三条均线多头排列时买入。确认趋势方向。", "🟢"),
    "volume_break": ("量价突破", "放量突破高点买入，缩量跌破卖出。量价配合。", "🟡"),
}

# ==================== 股票池 ====================
STOCK_GROUPS = {
    "★ 新手蓝筹": {
        "贵州茅台": "600519",
        "招商银行": "600036",
        "中国平安": "601318",
        "五粮液": "000858",
        "格力电器": "000651",
    },
    "🔬 科技成长": {
        "比亚迪": "002594",
        "宁德时代": "300750",
        "中芯国际": "688981",
        "东方财富": "300059",
        "隆基绿能": "601012",
    },
    "🍴 消费龙头": {
        "贵州茅台": "600519",
        "五粮液": "000858",
        "伊利股份": "600887",
        "海天味业": "603288",
    },
}

STOCK_POOL = {
    "贵州茅台": "600519",
    "招商银行": "600036",
    "中国平安": "601318",
    "五粮液": "000858",
    "格力电器": "000651",
    "比亚迪": "002594",
    "宁德时代": "300750",
    "中芯国际": "688981",
    "东方财富": "300059",
    "隆基绿能": "601012",
    "伊利股份": "600887",
    "海天味业": "603288",
}
STOCK_LIST = {v: k for k, v in STOCK_POOL.items()}

# ==================== 完整股票列表 ====================
from pathlib import Path as _Path
_SCAN_LIST_PATH = _Path(__file__).parent / "AQuant" / "data" / "cache" / "stock_list_00600.parquet"
if _SCAN_LIST_PATH.exists():
    _full_df = pd.read_parquet(_SCAN_LIST_PATH)
    FULL_STOCK_DF = _full_df[["code", "name"]].copy()
    FULL_CODE_LIST = FULL_STOCK_DF["code"].tolist()
    FULL_NAME_MAP = dict(zip(FULL_STOCK_DF["code"], FULL_STOCK_DF["name"]))
else:
    FULL_STOCK_DF = None
    FULL_CODE_LIST = list(STOCK_POOL.values())
    FULL_NAME_MAP = STOCK_LIST

# ==================== 样式 ====================
st.markdown("""<style>
.main-header { font-size: 1.8rem; font-weight: 700; }
.metric-card { background: linear-gradient(135deg, #fafafa 0%, #f0f0f0 100%); border-radius: 10px; padding: 18px 14px; text-align: center; border: 1px solid #e8e8e8; }
.metric-value { font-size: 1.5rem; font-weight: 700; }
.metric-label { font-size: 0.75rem; color: #888; margin-top: 4px; }
.up { color: #d32f2f; } .down { color: #2e7d32; }
.risk-low { color: #2e7d32; font-weight: 700; }
.risk-med { color: #f57c00; font-weight: 700; }
.risk-high { color: #d32f2f; font-weight: 700; }
.plain-summary { background: linear-gradient(135deg, #f3f8ff 0%, #e8f0fe 100%); border-radius: 10px; padding: 20px 24px; border: 1px solid #c8daf5; margin: 16px 0; font-size: 1.05rem; line-height: 1.8; }
</style>""", unsafe_allow_html=True)

# ==================== 工具函数 ====================
def cndate(d):
    """将日期转为中文格式：2024年1月15日"""
    if isinstance(d, pd.Timestamp): return f"{d.year}年{d.month}月{d.day}日"
    if isinstance(d, datetime): return f"{d.year}年{d.month}月{d.day}日"
    return str(d)[:10]

def cndate_short(d):
    """简写中文日期：2024/1/15"""
    if isinstance(d, pd.Timestamp): return f"{d.year}/{d.month}/{d.day}"
    return cndate(d).replace("年","/").replace("月","/").replace("日","")

@st.cache_data(ttl=600)
def fetch_stock_data(code, start, end):
    """获取股票数据（带缓存）"""
    cache = DataCache()
    df = cache.load(code, start, end)
    if df is None:
        df = DataFetcher.stock_daily(code, start=start, end=end)
        df = DataCleaner.clean(df)
        df = DataCleaner.add_returns(df)
        cache.save(df, code, start, end)
    return df

def gen_synthetic(n_days=500):
    np.random.seed(42)
    dates = pd.date_range("2023-01-01", periods=n_days, freq="B")
    prices = [50.0]
    for i in range(1, n_days):
        ret = np.random.normal(0.0003, 0.018)
        if i % 80 < 20: ret += 0.005
        prices.append(prices[-1] * (1 + ret))
    df = pd.DataFrame({
        "date": dates,
        "open": [p*(1+np.random.uniform(-0.005,0.005)) for p in prices],
        "high": [p*(1+abs(np.random.normal(0,0.01))) for p in prices],
        "low": [p*(1-abs(np.random.normal(0,0.01))) for p in prices],
        "close": prices,
        "volume": np.random.randint(5_000_000, 50_000_000, n_days)})
    df["amount"] = df["close"] * df["volume"] / 100
    df = DataCleaner.clean(df)
    return DataCleaner.add_returns(df)

def run_backtest(df, strategy_name, params, capital, commission, stamp_tax, slippage):
    strategy = get_strategy(strategy_name, params)
    engine = BacktestEngine(strategy, initial_capital=capital, commission=commission, stamp_tax=stamp_tax, slippage=slippage)
    results = engine.run(df)
    report = ReportGenerator.generate(results)
    return results, report, strategy

def get_risk_level(report):
    try:
        sharpe = float(report["夏普比率"])
        dd_str = report["最大回撤"].replace("-","").replace("%","")
        max_dd = abs(float(dd_str))
        if max_dd < 10 and sharpe > 1.0: return "低风险", "risk-low"
        elif max_dd < 25 and sharpe > 0.3: return "中等风险", "risk-med"
        else: return "高风险", "risk-high"
    except: return "未知", ""

def plain_summary(report, stock_name, strategy_name, start_date, end_date):
    ret = report["总收益率"].replace("+","").replace("%","")
    annual = report["年化收益率"].replace("+","").replace("%","")
    dd = report["最大回撤"]
    trades_n = report["交易次数"]
    win_rate = report["胜率"]
    risk_label, _ = get_risk_level(report)
    try:
        total_ret_f = float(ret)
        word = "盈利" if total_ret_f > 0 else "亏损"
    except: word = "损益"
    parts = [
        f"📅 **{start_date}** 至 **{end_date}** 期间",
        f"用 **{strategy_name}** 策略交易 **{stock_name}**，",
        f"**{word} {ret}%**，年化收益率 **{annual}%**。\n\n",
        f"期间最大回撤 **{dd}**，共完成 **{trades_n}** 笔交易，胜率 **{win_rate}**。\n\n",
        f"综合风险评估为**{risk_label}**。"
    ]
    if "低" in risk_label: parts.append("策略表现稳健，风险可控。")
    elif "中" in risk_label: parts.append("策略有一定波动，建议控制仓位。")
    elif "高" in risk_label: parts.append("策略风险较高，请谨慎使用。")
    return "".join(parts)

def render_metrics(report):
    cols = st.columns(6)
    items = [
        ("总收益率", report["总收益率"]),
        ("年化收益", report["年化收益率"]),
        ("夏普比率", report["夏普比率"]),
        ("最大回撤", report["最大回撤"]),
        ("胜率", report["胜率"]),
        ("Calmar", report["Calmar比率"]),
    ]
    for col, (label, value) in zip(cols, items):
        v = value.replace("+","").replace("%","")
        try: cls = "up" if float(v) > 0 else "down"
        except: cls = ""
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-value {cls}">{value}</div><div class="metric-label">{label}</div></div>', unsafe_allow_html=True)

def render_equity_chart(daily, capital):
    daily = daily.copy()
    daily["cummax"] = daily["total_value"].expanding().max()
    daily["drawdown"] = (daily["total_value"] - daily["cummax"]) / daily["cummax"] * 100
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.65, 0.35], subplot_titles=("资产权益曲线", "回撤 (%)"))
    fig.add_trace(go.Scatter(x=daily["date"], y=daily["total_value"], mode="lines", name="总资产", line=dict(color="#d32f2f", width=2), fill="tozeroy", fillcolor="rgba(211,47,47,0.06)"), row=1, col=1)
    fig.add_hline(y=capital, line_dash="dash", line_color="#999", annotation_text="初始资金", row=1, col=1)
    fig.add_trace(go.Scatter(x=daily["date"], y=daily["drawdown"], mode="lines", name="回撤", line=dict(color="#1565c0", width=1.5), fill="tozeroy", fillcolor="rgba(21,101,192,0.08)"), row=2, col=1)
    fig.add_hline(y=0, line_color="#ccc", row=2, col=1)
    fig.update_layout(height=480, margin=dict(t=40,b=20,l=40,r=20), hovermode="x unified", showlegend=False, template="plotly_white")
    st.plotly_chart(fig, width="stretch")

def render_trades(trades):
    if trades.empty: st.caption("无交易记录"); return
    t = trades.copy()
    if "pnl_pct" in t.columns: t["盈亏"] = t["pnl_pct"].apply(lambda x: f"{x*100:+.2f}%" if pd.notna(x) else "-")
    if "date" in t.columns: t["日期"] = t["date"].apply(cndate_short)
    cols = [c for c in ["日期","action","price","lots","盈亏","cash_after"] if c in t.columns]
    t = t[cols].rename(columns={"action":"操作","price":"价格","lots":"数量","cash_after":"现金余额"})
    st.dataframe(t, width="stretch", hide_index=True)

# ==================== 侧边栏 ====================
with st.sidebar:
    st.markdown("## Lcodex量化260605V2.0")

    beginner_mode = st.toggle("新手模式", value=True, help="简化界面，适合首次使用")

    st.markdown("---")
    data_mode = st.radio("数据来源", ["📡 真实A股", "🎲 模拟数据"], index=0, horizontal=True)

    if data_mode == "📡 真实A股":
        group_options = list(STOCK_GROUPS.keys())
        selected_group = st.selectbox("股票分组", group_options)
        stock_name = st.selectbox("选择股票", list(STOCK_GROUPS[selected_group].keys()))
        stock_code = STOCK_GROUPS[selected_group][stock_name]

        if not beginner_mode:
            show_code = st.text_input("或手动输入代码", value="", max_chars=6, placeholder="如 600519")
            if show_code.strip():
                stock_code = show_code.strip()
                stock_name = STOCK_LIST.get(stock_code, stock_code)

        st.markdown("**日期范围**")
        MONTHS_CN = ["1月","2月","3月","4月","5月","6月","7月","8月","9月","10月","11月","12月"]
        c1,c2,c3 = st.columns(3)
        with c1: sy = st.selectbox("起始年", list(range(2020,2027)), index=4, key="sy")
        with c2: sm = st.selectbox("起始月", MONTHS_CN, index=0, key="sm")
        with c3: sd = st.selectbox("起始日", list(range(1,32)), index=0, key="sd")
        d1,d2,d3 = st.columns(3)
        with d1: ey = st.selectbox("结束年", list(range(2020,2027)), index=5, key="ey")
        with d2: em = st.selectbox("结束月", MONTHS_CN, index=5, key="em")
        with d3: ed = st.selectbox("结束日", list(range(1,32)), index=0, key="ed")
        start_date = datetime(sy, int(sm.replace("月","")), sd)
        end_date = datetime(ey, int(em.replace("月","")), min(ed,28))
    else:
        stock_code = "SYN"
        stock_name = "模拟数据"
        start_date = end_date = None
        n_days = st.slider("模拟交易日数", 100, 1000, 500, 50)

    st.markdown("---")
    if not beginner_mode:
        st.markdown("### 策略")
    else:
        st.markdown("**选择策略**")

    strategies = list_strategies()

    if beginner_mode:
        # === 新手模式 ===
        strategy_name = st.selectbox("策略", list(STRATEGY_PLAIN.keys()), format_func=lambda x: f"{STRATEGY_PLAIN[x][2]} {STRATEGY_PLAIN[x][0]}")
        st.caption(f"💡 {STRATEGY_PLAIN[strategy_name][1]}")
        mode = st.radio("分析模式", ["📋 单策略回测", "📊 策略对比"], index=0, horizontal=True)
        params = {}
    else:
        # === 专家模式：全功能 ===
        mode = st.radio("分析模式", ["📋 单策略回测", "📊 策略对比", "🔍 参数优化", "🔎 信号扫描"], index=0, horizontal=True)

        if mode == "🔎 信号扫描":
            scan_strategy_name = st.selectbox("选择扫描策略", list(strategies.keys()), format_func=lambda x: f"{x} - {strategies[x]}")
            st.markdown("**扫描范围 · 00/600 A股**")
            total_available = len(FULL_CODE_LIST)
            st.caption(f"股票池共 {total_available} 只（深市00xxxx + 沪市600xxx）")
            if "scan_pool_codes" not in st.session_state:
                st.session_state["scan_pool_codes"] = FULL_CODE_LIST[:30]
            scan_search = st.text_input("搜索股票", value="", placeholder="输入代码或名称关键词", help="输入代码数字或股票名称关键词，留空则显示全部")
            if scan_search.strip():
                kw = scan_search.strip()
                if FULL_STOCK_DF is not None:
                    filtered = FULL_STOCK_DF[FULL_STOCK_DF["code"].str.contains(kw) | FULL_STOCK_DF["name"].str.contains(kw)]
                    scan_options = filtered["code"].tolist()[:200] if len(filtered) > 0 else []
                else: scan_options = []
            else:
                cur_sel = len(st.session_state["scan_pool_codes"])
                if cur_sel <= 100: scan_options = FULL_CODE_LIST[:100]
                elif cur_sel <= 500: scan_options = FULL_CODE_LIST[:500]
                else: scan_options = FULL_CODE_LIST
            c1,c2,c3,c4 = st.columns(4)
            with c1:
                if st.button("前30只", help="默认，扫描速度最快"): st.session_state["scan_pool_codes"] = FULL_CODE_LIST[:30]; st.rerun()
            with c2:
                if st.button("前100只", help="覆盖主要股票"): st.session_state["scan_pool_codes"] = FULL_CODE_LIST[:100]; st.rerun()
            with c3:
                if st.button("前500只", help="较全面扫描"): st.session_state["scan_pool_codes"] = FULL_CODE_LIST[:500]; st.rerun()
            with c4:
                if st.button("全部3327只", help="耗时约10分钟，慎用"): st.session_state["scan_pool_codes"] = FULL_CODE_LIST; st.rerun()
            valid_in_options = [c for c in st.session_state["scan_pool_codes"] if c in scan_options]
            if valid_in_options: st.session_state["scan_pool_codes"] = valid_in_options
            scan_pool_codes = st.multiselect("已选股票（可搜索后多选）", scan_options, key="scan_pool_codes", format_func=lambda x: f"{x} {FULL_NAME_MAP.get(x, x)}")
            scan_custom = st.text_area("手动补充代码", value="", placeholder="每行一个6位代码，如 002530 600519", help="输入6位股票代码，每行一个，将合并到上方选择中")
            scan_stock_codes = list(scan_pool_codes)
            scan_stock_names = {c: FULL_NAME_MAP.get(c, c) for c in scan_stock_codes}
            if scan_custom.strip():
                for line in scan_custom.strip().split("\n"):
                    code = line.strip()
                    if len(code) == 6 and code.isdigit() and code not in scan_stock_codes:
                        scan_stock_codes.append(code)
                        scan_stock_names[code] = FULL_NAME_MAP.get(code, STOCK_LIST.get(code, code))
            if not scan_stock_codes: scan_stock_codes = FULL_CODE_LIST[:30]; scan_stock_names = {c: FULL_NAME_MAP.get(c, c) for c in scan_stock_codes}
            st.caption(f"已选 {len(scan_stock_codes)} 只股票，点击下方按钮开始扫描")

        elif mode == "🔍 参数优化":
            strategy_name = st.selectbox("选择策略", list(strategies.keys()), format_func=lambda x: f"{x} - {strategies[x]}")
            st.markdown("**参数搜索范围**")
            params = {}
            if strategy_name == "ma_cross":
                params["fast"] = st.slider("快线范围", 3, 20, (3, 10), 1)
                params["slow"] = st.slider("慢线范围", 10, 60, (15, 40), 5)
            elif strategy_name == "macd":
                params["rsi_buy_max"] = st.slider("RSI买入上限范围", 50, 90, (60, 80), 5)
                params["rsi_sell_min"] = st.slider("RSI卖出下限范围", 50, 90, (60, 80), 5)
            elif strategy_name == "mean_rev":
                params["entry_thresh"] = st.slider("入场阈值范围", 0.0, 0.3, (0.05, 0.2), 0.05)
                params["exit_thresh"] = st.slider("出场阈值范围", 0.4, 0.8, (0.4, 0.7), 0.05)

        else:
            # 单策略回测 or 策略对比
            if mode == "📊 策略对比":
                compare_strategies = st.multiselect("选择要对比的策略", list(strategies.keys()), default=["ma_cross","macd","momentum"], format_func=lambda x: f"{x} - {strategies[x]}")
            else:
                strategy_name = st.selectbox("选择策略", list(strategies.keys()), format_func=lambda x: f"{x} - {strategies[x]}")

            st.markdown("**策略参数**")
            params = {}
            if strategy_name == "ma_cross":
                c1,c2 = st.columns(2)
                with c1: params["fast"] = st.number_input("快线", 3, 30, 5)
                with c2: params["slow"] = st.number_input("慢线", 10, 60, 20)
            elif strategy_name == "macd":
                c1,c2 = st.columns(2)
                with c1: params["rsi_buy_max"] = st.slider("RSI买入上限", 50, 90, 70)
                with c2: params["rsi_sell_min"] = st.slider("RSI卖出下限", 50, 90, 70)
            elif strategy_name == "mean_rev":
                c1,c2 = st.columns(2)
                with c1: params["entry_thresh"] = st.slider("入场阈值(BB%)", 0.0, 0.5, 0.1, 0.05)
                with c2: params["exit_thresh"] = st.slider("出场阈值(BB%)", 0.3, 1.0, 0.5, 0.05)
            elif strategy_name == "momentum":
                c1,c2 = st.columns(2)
                with c1: params["lookback"] = st.number_input("回顾周期", 5, 60, 20)
                with c2: params["vol_ratio_min"] = st.slider("放量倍数", 1.0, 3.0, 1.2, 0.1)
            elif strategy_name == "rsi":
                c1,c2,c3 = st.columns(3)
                with c1: params["oversold"] = st.number_input("超卖线", 10, 50, 30)
                with c2: params["overbought"] = st.number_input("超买线", 50, 90, 70)
                with c3: params["period"] = st.number_input("周期", 6, 30, 14)
            elif strategy_name == "kdj":
                c1,c2 = st.columns(2)
                with c1: params["oversold"] = st.slider("超卖线", 10, 40, 20)
                with c2: params["overbought"] = st.slider("超买线", 60, 90, 80)
            elif strategy_name == "bollinger":
                c1,c2 = st.columns(2)
                with c1: params["entry"] = st.slider("入场阈值", 0.01, 0.2, 0.05, 0.01)
                with c2: params["exit"] = st.slider("出场阈值", 0.8, 0.99, 0.95, 0.01)
            elif strategy_name == "triple_ma":
                c1,c2,c3 = st.columns(3)
                with c1: params["short"] = st.number_input("短线", 3, 15, 5)
                with c2: params["mid"] = st.number_input("中线", 10, 40, 20)
                with c3: params["long"] = st.number_input("长线", 30, 120, 60)
            elif strategy_name == "volume_break":
                c1,c2 = st.columns(2)
                with c1: params["lookback"] = st.number_input("回顾周期", 5, 60, 20)
                with c2: params["vol_ratio"] = st.slider("量比阈值", 1.0, 3.0, 1.5, 0.1)

    st.markdown("---")

    # ===== 交易设置 =====
    if mode != "🔎 信号扫描":
        if not beginner_mode:
            st.markdown("### 💰 交易设置")
            capital = st.number_input("初始资金(万)", 1, 5000, 100, 10) * 10000
            st.markdown("**交易成本**")
            c1,c2,c3 = st.columns(3)
            with c1: commission = st.number_input("佣金(万分之)", 0.0, 10.0, 3.0, 0.5) / 10000
            with c2: stamp_tax = st.number_input("印花税(千分之)", 0.0, 3.0, 1.0, 0.1) / 1000
            with c3: slippage = st.number_input("滑点(千分之)", 0.0, 5.0, 1.0, 0.1) / 1000
        else:
            capital = INITIAL_CAPITAL
            commission = 0.0003; stamp_tax = 0.001; slippage = 0.001
    else:
        capital = 1000000; commission = 0.0003; stamp_tax = 0.001; slippage = 0.001

    btn_label = {"📋 单策略回测":"▶ 开始回测", "📊 策略对比":"▶ 开始对比", "🔍 参数优化":"▶ 开始优化", "🔎 信号扫描":"🔍 开始扫描"}
    run_btn = st.button(btn_label.get(mode, "▶ 开始分析"), type="primary", width="stretch")

# ==================== 主页面 ====================
st.markdown('<p class="main-header">📈 Lcodex量化260605V2.0</p>', unsafe_allow_html=True)
st.caption("真实A股数据 · 多策略回测 · 参数优化 · 专业绩效分析")

if not run_btn:
    st.info("👈 在左侧设置参数后点击「开始分析」")
    st.markdown("---")
    st.markdown("### 内置策略一览")
    st.caption("🟢=低风险 🟡=中等风险 🔴=高风险")
    cols = st.columns(3)
    for i, (key, (title, desc, risk)) in enumerate(STRATEGY_PLAIN.items()):
        with cols[i % 3]:
            st.markdown(f"**{risk} {title}**  `{key}`")
            st.caption(desc)
    st.stop()

# ==================== 加载数据 ====================
with st.spinner("⏳ 正在获取行情数据..."):
    try:
        if data_mode == "📡 真实A股" and stock_code not in ("SYN","000SYN"):
            start_s = start_date.strftime("%Y%m%d") if start_date else "20240101"
            end_s = end_date.strftime("%Y%m%d") if end_date else datetime.now().strftime("%Y%m%d")
            df = fetch_stock_data(stock_code, start_s, end_s)
        else:
            df = gen_synthetic(n_days)
        actual_start = cndate(df["date"].iloc[0])
        actual_end = cndate(df["date"].iloc[-1])
        st.success(f"✅ 数据加载完成 · {stock_name}({stock_code}) · {len(df)} 条K线 · {actual_start} ~ {actual_end}")
    except Exception as e:
        st.error(f"❌ 数据获取失败: {e}")
        st.stop()

# ==================== 信号扫描模式 ====================
if mode == "🔎 信号扫描":
    st.markdown("---")
    st.markdown(f"### 🔎 信号扫描 · {scan_strategy_name}")
    st.caption(f"策略: {strategies.get(scan_strategy_name, scan_strategy_name)} · 扫描 {len(scan_stock_codes)} 只股票")

    with st.spinner("⏳ 正在扫描信号..."):
        scan_results = []
        scan_data_cache = {}
        scan_strategy_obj = get_strategy(scan_strategy_name)
        progress_bar = st.progress(0)
        total = len(scan_stock_codes)
        for idx, code in enumerate(scan_stock_codes):
            try:
                df2 = fetch_stock_data(code, (datetime.now() - timedelta(days=120)).strftime("%Y%m%d"), datetime.now().strftime("%Y%m%d"))
                sig_df = scan_strategy_obj.generate_signals(df2)
                latest_sig = sig_df["signal"].iloc[-1]
                sig_date = sig_df["date"].iloc[-1]
                sig_str = "🟢 买入" if latest_sig == 1 else ("🔴 卖出" if latest_sig == -1 else "⚪ 无信号")
                last_signal_row = None
                for i2 in range(len(sig_df)-1, max(len(sig_df)-30, -1), -1):
                    if sig_df["signal"].iloc[i2] != 0:
                        last_signal_row = sig_df.iloc[i2]
                        break
                rt = DataFetcher.stock_realtime(code)
                name = scan_stock_names.get(code, rt.get("name", code))
                current_price = rt.get("price", df2["close"].iloc[-1])
                change_pct = rt.get("change_pct", 0)
                scan_results.append({"代码": code, "名称": name, "现价": f"{current_price:.2f}", "涨跌幅": f"{change_pct:+.2f}%" if change_pct else "-", "信号": sig_str, "信号日期": cndate_short(sig_date) if latest_sig != 0 else "-", "参考价": f"{last_signal_row['close']:.2f}" if last_signal_row is not None else "-", "买入": 1 if latest_sig == 1 else 0, "卖出": 1 if latest_sig == -1 else 0})
                scan_data_cache[code] = {"df": df2, "sig_df": sig_df, "name": name, "rt": rt}
            except Exception as e:
                name = scan_stock_names.get(code, code)
                scan_results.append({"代码": code, "名称": name, "现价": "-", "涨跌幅": "-", "信号": f"❌{str(e)[:20]}", "信号日期": "-", "参考价": "-", "买入": 0, "卖出": 0})
            progress_bar.progress((idx+1)/total)
        progress_bar.empty()

    if scan_results:
        res_df = pd.DataFrame(scan_results)
        def highlight_signal(row):
            if "买入" in str(row["信号"]): return ["background-color: #e8f5e9"]*len(row)
            elif "卖出" in str(row["信号"]): return ["background-color: #ffebee"]*len(row)
            return [""]*len(row)
        styled = res_df.style.apply(highlight_signal, axis=1)
        st.dataframe(styled, width="stretch", hide_index=True)
        buy_count = sum(1 for r in scan_results if "买入" in str(r["信号"]))
        sell_count = sum(1 for r in scan_results if "卖出" in str(r["信号"]))
        c1,c2,c3 = st.columns(3)
        with c1: st.metric("🟢 买入信号", f"{buy_count} 只")
        with c2: st.metric("🔴 卖出信号", f"{sell_count} 只")
        with c3: st.metric("📊 扫描总数", f"{len(scan_results)} 只")

        st.markdown("---")
        st.markdown("### 📈 个股走势查看")
        valid_stocks = [f"{r['代码']} {r['名称']}" for r in scan_results if "❌" not in str(r["信号"])]
        if valid_stocks:
            selected_stock = st.selectbox("选择股票查看详细走势", valid_stocks)
            sel_code = selected_stock.split()[0]
            cache = scan_data_cache.get(sel_code, {})
            if cache:
                stock_df2 = cache["df"]
                sig_df2 = cache["sig_df"]
                stock_name2 = cache["name"]
                st.markdown(f"#### 🕯️ {stock_name2}({sel_code}) 日线图")
                fig = go.Figure()
                fig.add_trace(go.Candlestick(x=stock_df2["date"].iloc[-60:], open=stock_df2["open"].iloc[-60:], high=stock_df2["high"].iloc[-60:], low=stock_df2["low"].iloc[-60:], close=stock_df2["close"].iloc[-60:], name="K线", increasing=dict(line=dict(color="#d32f2f"), fillcolor="#d32f2f"), decreasing=dict(line=dict(color="#2e7d32"), fillcolor="#2e7d32")))
                if "ma5" in stock_df2.columns:
                    fig.add_trace(go.Scatter(x=stock_df2["date"].iloc[-60:], y=stock_df2["ma5"].iloc[-60:], mode="lines", name="MA5", line=dict(color="#ff9800", width=1)))
                if "ma20" in stock_df2.columns:
                    fig.add_trace(go.Scatter(x=stock_df2["date"].iloc[-60:], y=stock_df2["ma20"].iloc[-60:], mode="lines", name="MA20", line=dict(color="#2196f3", width=1)))
                buy_idx = sig_df2.iloc[-60:][sig_df2["signal"].iloc[-60:] == 1]
                sell_idx = sig_df2.iloc[-60:][sig_df2["signal"].iloc[-60:] == -1]
                if len(buy_idx) > 0:
                    fig.add_trace(go.Scatter(x=buy_idx["date"], y=buy_idx["close"]*0.98, mode="markers", name="买入", marker=dict(symbol="triangle-up", size=12, color="#d32f2f")))
                if len(sell_idx) > 0:
                    fig.add_trace(go.Scatter(x=sell_idx["date"], y=sell_idx["close"]*1.02, mode="markers", name="卖出", marker=dict(symbol="triangle-down", size=12, color="#2e7d32")))
                fig.update_layout(height=420, margin=dict(t=10,b=20,l=40,r=20), hovermode="x unified", template="plotly_white", xaxis_rangeslider_visible=False)
                st.plotly_chart(fig, width="stretch")

                st.markdown(f"#### ⏱️ {stock_name2}({sel_code}) 分时图")
                min_df = DataFetcher.stock_minute(sel_code)
                if not min_df.empty and len(min_df) > 1:
                    fig2 = go.Figure()
                    fig2.add_trace(go.Scatter(x=min_df["time"], y=min_df["price"], mode="lines", name="价格", line=dict(color="#d32f2f", width=1.5), fill="tozeroy", fillcolor="rgba(211,47,47,0.06)"))
                    if "avg_price" in min_df.columns:
                        fig2.add_trace(go.Scatter(x=min_df["time"], y=min_df["avg_price"], mode="lines", name="均价", line=dict(color="#ff9800", width=1, dash="dash")))
                    if cache.get("rt",{}).get("prev_close"):
                        fig2.add_hline(y=cache["rt"]["prev_close"], line_dash="dot", line_color="#999", annotation_text="昨收")
                    fig2.update_layout(height=320, margin=dict(t=10,b=20,l=40,r=20), hovermode="x unified", template="plotly_white")
                    st.plotly_chart(fig2, width="stretch")
                else:
                    st.caption("⏸️ 非交易时间，暂无分时数据")
    else:
        st.warning("未获取到任何有效数据")
    st.markdown("---")
    st.caption("⚠️ 信号扫描结果基于技术指标计算，仅供参考，不构成投资建议。请结合基本面分析做出决策。")
    st.stop()

# ==================== 策略对比模式 ====================
if mode == "📊 策略对比":
    if not compare_strategies:
        st.warning("请至少选择一个策略")
        st.stop()

    with st.spinner("⏳ 多策略回测对比中..."):
        all_reports = {}
        all_daily = {}
        default_params = {"ma_cross": {"fast":5,"slow":20}, "macd": {"rsi_buy_max":70,"rsi_sell_min":70}, "mean_rev": {"entry_thresh":0.1,"exit_thresh":0.5}, "momentum": {"lookback":20,"vol_ratio_min":1.2}, "rsi": {"oversold":30,"overbought":70,"period":14}, "kdj": {"oversold":20,"overbought":80}, "bollinger": {"entry":0.05,"exit":0.95}, "triple_ma": {"short":5,"mid":20,"long":60}, "volume_break": {"lookback":20,"vol_ratio":1.5}}
        for sname in compare_strategies:
            _, report, strat = run_backtest(df, sname, default_params.get(sname,{}), capital, commission, stamp_tax, slippage)
            all_reports[sname] = report
            all_daily[sname] = _

    st.markdown("---")
    st.markdown(f"### 📊 策略对比 · {stock_name}({stock_code})")
    comp_data = []
    for sname in compare_strategies:
        r = all_reports[sname]
        comp_data.append({"策略": sname, "总收益率": r["总收益率"], "年化收益": r["年化收益率"], "夏普比率": r["夏普比率"], "最大回撤": r["最大回撤"], "Calmar": r["Calmar比率"], "交易次数": r["交易次数"], "胜率": r["胜率"]})
    comp_df = pd.DataFrame(comp_data)
    st.dataframe(comp_df, width="stretch", hide_index=True)

    st.markdown(f"### 📈 权益曲线对比 · {stock_name}({stock_code})")
    fig = go.Figure()
    colors = ["#d32f2f", "#1565c0", "#2e7d32", "#f57c00", "#7b1fa2", "#00838f"]
    for i, sname in enumerate(compare_strategies):
        daily2 = all_daily[sname]["daily"]
        fig.add_trace(go.Scatter(x=daily2["date"], y=daily2["total_value"], mode="lines", name=f"{sname} ({all_reports[sname]['总收益率']})", line=dict(color=colors[i%len(colors)], width=2)))
    fig.add_hline(y=capital, line_dash="dash", line_color="#999", annotation_text="初始资金")
    fig.update_layout(height=450, margin=dict(t=10,b=20,l=40,r=20), hovermode="x unified", template="plotly_white", legend=dict(orientation="h", yanchor="bottom", y=1.02))
    st.plotly_chart(fig, width="stretch")

    st.markdown(f"### 📉 回撤对比 · {stock_name}({stock_code})")
    fig2 = go.Figure()
    for i, sname in enumerate(compare_strategies):
        daily2 = all_daily[sname]["daily"].copy()
        daily2["cummax"] = daily2["total_value"].expanding().max()
        daily2["dd"] = (daily2["total_value"] - daily2["cummax"]) / daily2["cummax"] * 100
        fig2.add_trace(go.Scatter(x=daily2["date"], y=daily2["dd"], mode="lines", name=sname, line=dict(color=colors[i%len(colors)], width=1.5)))
    fig2.add_hline(y=0, line_color="#ccc")
    fig2.update_layout(height=300, margin=dict(t=10,b=20,l=40,r=20), hovermode="x unified", template="plotly_white", legend=dict(orientation="h", yanchor="bottom", y=1.02))
    st.plotly_chart(fig2, width="stretch")
    st.stop()

# ==================== 参数优化模式 ====================
if mode == "🔍 参数优化":
    st.markdown("---")
    st.markdown(f"### 🔍 参数优化 · {stock_name}({stock_code}) · {strategy_name}")

    from itertools import product
    grid = {}
    for k, v in params.items():
        if isinstance(v, tuple):
            if k in ("fast","slow","lookback"):
                step2 = 2 if k != "lookback" else 5
                grid[k] = list(range(v[0], v[1]+1, step2))
            elif k in ("rsi_buy_max","rsi_sell_min"):
                grid[k] = list(range(v[0], v[1]+1, 5))
            else:
                vals = np.arange(v[0], v[1]+0.01, (v[1]-v[0])/4)
                grid[k] = [round(x,2) for x in vals]
    total_combos = 1
    for v in grid.values(): total_combos *= len(v)
    st.caption(f"搜索空间: {' × '.join(f'{k}={v}' for k,v in grid.items())} = {total_combos:.0f} 组")

    with st.spinner("⏳ 网格搜索中..."):
        res_df = param_grid_search(df, strategy_name, capital, commission, stamp_tax, slippage, grid)

    if res_df.empty:
        st.warning("搜索未产生有效结果")
        st.stop()

    st.success(f"✅ 完成 {len(res_df)} 组参数测试")
    st.markdown("### 🏆 最优参数（按夏普排序）")
    show_cols = [c for c in res_df.columns if c not in ("胜率",)]
    st.dataframe(res_df.head(20)[show_cols], width="stretch", hide_index=True)

    best = res_df.iloc[0]
    best_params = {k: best[k] for k in grid.keys()}
    st.markdown(f"### 🥇 最优参数 · {stock_name}({stock_code}) · {best_params}")
    _, report, _ = run_backtest(df, strategy_name, best_params, capital, commission, stamp_tax, slippage)
    render_metrics(report)

    if len(grid) == 2:
        st.markdown("### 🔥 参数热力图（夏普比率）")
        k1, k2 = list(grid.keys())
        pivot = res_df.pivot_table(values="夏普", index=k1, columns=k2, aggfunc="max")
        fig3 = go.Figure(data=go.Heatmap(z=pivot.values, x=pivot.columns, y=pivot.index, colorscale="RdYlGn", text=np.round(pivot.values,2), texttemplate="%{text}", textfont={"size":10}))
        fig3.update_layout(height=400, margin=dict(t=10,b=20,l=40,r=20), template="plotly_white")
        fig3.update_xaxes(title=k2); fig3.update_yaxes(title=k1)
        st.plotly_chart(fig3, width="stretch")
    st.stop()

# ==================== 单策略回测 ====================
if mode == "📋 单策略回测":
    st.markdown("---")
    st.markdown(f"### 📋 回测结果 · {stock_name}({stock_code})")

    with st.spinner("⏳ 回测计算中..."):
        results, report, strategy = run_backtest(df, strategy_name, params, capital, commission, stamp_tax, slippage)

    render_metrics(report)

    risk_label, risk_class = get_risk_level(report)
    c1,c2 = st.columns(2)
    with c1: st.markdown(f"风险评估：<span class='{risk_class}'>{risk_label}</span>", unsafe_allow_html=True)
    with c2: st.caption(f"策略：{strategy}")

    ds = cndate_short(df["date"].iloc[0])
    de = cndate_short(df["date"].iloc[-1])
    sname = STRATEGY_PLAIN.get(strategy_name, (strategy_name,))[0]
    summary = plain_summary(report, stock_name, sname, ds, de)
    st.markdown(f'<div class="plain-summary">{summary}</div>', unsafe_allow_html=True)

    st.markdown("---")
    render_equity_chart(results["daily"], capital)

    st.markdown("---")
    st.markdown("### 📜 交易明细")
    render_trades(results["trades"])

    st.markdown("---")
    st.markdown("### 📊 每日资金明细")
    d = results["daily"][["date","close","position","cash","market_value","total_value"]].copy()
    d["date"] = d["date"].apply(cndate)
    d.columns = ["日期","收盘价","持仓(股)","现金","持仓市值","总资产"]
    st.dataframe(d.round(2), width="stretch", hide_index=True)

    st.markdown("---")
    st.caption(f"佣金: {commission*10000:.1f}‱ · 印花税: {stamp_tax*1000:.1f}‰(卖出) · 滑点: {slippage*1000:.1f}‰ · 初始资金: {capital:,.0f}")
