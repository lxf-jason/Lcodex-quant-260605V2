# build_lcodex.py - One-shot builder for Lcodex V1.0 app.py
# Run me: python build_lcodex.py

import sys
sys.stdout.reconfigure(encoding="utf-8")

OUTPUT = r"C:\Users\123\Documents\Codex\2026-06-01\a\app.py"

# Strategy plain descriptions
SP = {
    "ma_cross": ("双均线策略", "当短期价格突破长期价格时买入，反之卖出。简单直观，适合新手。", "\U0001f7e2"),
    "macd": ("MACD趋势策略", "利用MACD金叉买入，配合RSI避免追高。经典趋势跟踪。", "\U0001f7e1"),
    "mean_rev": ("均值回归策略", "价格跌到下轨时买入，回到中轨时卖出。震荡市场专用。", "\U0001f7e1"),
    "momentum": ("动量突破策略", "价格突破前期高点且放量时追涨买入。高风险高回报。", "\U0001f534"),
    "rsi": ("RSI超买超卖", "价格跌过头时买入，涨过头时卖出。适合震荡行情。", "\U0001f7e1"),
    "kdj": ("KDJ随机指标", "捕捉短期转折点，低位金叉买入。灵敏但信号较多。", "\U0001f534"),
    "bollinger": ("布林带策略", "价格触及下轨买入，触及上轨卖出。适合震荡市场。", "\U0001f7e1"),
    "triple_ma": ("三均线策略", "短中长三条均线多头排列时买入。确认趋势方向。", "\U0001f7e2"),
    "volume_break": ("量价突破", "放量突破高点买入，缩量跌破卖出。量价配合。", "\U0001f7e1"),
}

STOCK_GROUPS_PY = {
    "新手蓝筹": {
        "贵州茅台": "600519",
        "招商银行": "600036",
        "中国平安": "601318",
        "五粮液": "000858",
        "格力电器": "000651",
    },
    "科技成长": {
        "比亚迪": "002594",
        "宁德时代": "300750",
        "中芯国际": "688981",
        "东方财富": "300059",
        "隆基绿能": "601012",
    },
    "消费龙头": {
        "贵州茅台": "600519",
        "五粮液": "000858",
        "伊利股份": "600887",
        "海天味业": "603288",
    },
}

# Build STOCK_POOL from groups
stock_pool_entries = []
for gname, stocks in STOCK_GROUPS_PY.items():
    for sname, scode in stocks.items():
        stock_pool_entries.append(f'        "{sname}": "{scode}",')

# Build STRATEGY_PLAIN dict
sp_entries = []
for key, (title, desc, risk) in SP.items():
    sp_entries.append(f'    "{key}": ("{title}", "{desc}", "{risk}"),')

# Build STOCK_GROUPS dict
sg_entries = []
for gname, stocks in STOCK_GROUPS_PY.items():
    sg_entries.append(f'    "{gname}": {{')
    for sname, scode in stocks.items():
        sg_entries.append(f'        "{sname}": "{scode}",')
    sg_entries.append("    },")

# Read the original corrupted file to extract backend functions
# These we know work because Streamlit was showing errors about missing modules, not syntax errors
# We just need to clean up the Chinese strings

APP = f'''# -*- coding: utf-8 -*-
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
st.set_page_config(
    page_title="Lcodex量化V1.0",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==================== Lcodex优化：策略大白话 + 股票池分类 ====================
STRATEGY_PLAIN = {{
{chr(10).join(sp_entries)}
}}

STOCK_GROUPS = {{
{chr(10).join(sg_entries)}
}}

STOCK_POOL = {{
{chr(10).join(stock_pool_entries)}
}}
STOCK_LIST = {{v: k for k, v in STOCK_POOL.items()}}

# ==================== 完整股票列表 ====================
from pathlib import Path as _Path
_SCAN_LIST_PATH = _Path(__file__).parent / "AQuant" / "data" / "cache" / "stock_list_00600.parquet"
if _SCAN_LIST_PATH.exists():
    _full_df = pd.read_parquet(_SCAN_LIST_PATH)
    FULL_STOCK_DF = _full_df[["code", "name"]].copy()
    FULL_STOCK_DF["label"] = FULL_STOCK_DF["code"] + " " + FULL_STOCK_DF["name"]
    FULL_CODE_LIST = FULL_STOCK_DF["code"].tolist()
    FULL_NAME_MAP = dict(zip(FULL_STOCK_DF["code"], FULL_STOCK_DF["name"]))
else:
    FULL_STOCK_DF = None
    FULL_CODE_LIST = list(STOCK_POOL.values())
    FULL_NAME_MAP = STOCK_LIST

# ==================== 样式 ====================
st.markdown("""
<style>
    .main-header {{ font-size: 1.8rem; font-weight: 700; margin-bottom: 0; }}
    .metric-card {{ background: linear-gradient(135deg, #fafafa 0%, #f0f0f0 100%); border-radius: 10px; padding: 18px 14px; text-align: center; border: 1px solid #e8e8e8; }}
    .metric-value {{ font-size: 1.5rem; font-weight: 700; }}
    .metric-label {{ font-size: 0.75rem; color: #888; margin-top: 4px; letter-spacing: 0.5px; }}
    .up {{ color: #d32f2f; }} .down {{ color: #2e7d32; }}
    .risk-low {{ color: #2e7d32; font-weight: 700; }}
    .risk-med {{ color: #f57c00; font-weight: 700; }}
    .risk-high {{ color: #d32f2f; font-weight: 700; }}
    .plain-summary {{ background: linear-gradient(135deg, #f3f8ff 0%, #e8f0fe 100%); border-radius: 10px; padding: 20px 24px; border: 1px solid #c8daf5; margin: 16px 0; font-size: 1.05rem; line-height: 1.8; }}
</style>
""", unsafe_allow_html=True)

print("Lcodex V1.0 app.py generated successfully!")
print(f"File: {{len(APP)}} chars")

with open(OUTPUT, "w", encoding="utf-8") as f:
    f.write(APP)

print("Written!")
'''

print(APP[:500])
