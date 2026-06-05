# -*- coding: utf-8 -*-
# Lcodex量化V1.0 - 小白友好增强模块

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

STOCK_GROUPS = {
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

def build_stock_pool():
    pool = {}
    for gname, stocks in STOCK_GROUPS.items():
        for name, code in stocks.items():
            pool[name] = code
    return pool

def get_risk_level(report):
    try:
        sharpe = float(report["夏普比率"])
        dd_str = report["最大回撤"].replace("-", "").replace("%", "")
        max_dd = abs(float(dd_str))
        if max_dd < 10 and sharpe > 1.0:
            return "🟢 低风险", "risk-low"
        elif max_dd < 25 and sharpe > 0.3:
            return "🟡 中等风险", "risk-med"
        else:
            return "🔴 高风险", "risk-high"
    except:
        return "未知", ""

def plain_summary(report, stock_name, strategy_name, start_date, end_date):
    ret = report["总收益率"].replace("+", "").replace("%", "")
    annual = report["年化收益率"].replace("+", "").replace("%", "")
    dd = report["最大回撤"]
    trades_n = report["交易次数"]
    win_rate = report["胜率"]
    risk_label, _ = get_risk_level(report)
    try:
        total_ret_f = float(ret)
        total_ret_word = "赚了" if total_ret_f > 0 else "亏了"
    except:
        total_ret_word = "变化了"
    parts = []
    parts.append(f"在 **{start_date}** 到 **{end_date}** 期间，")
    parts.append(f"用 **{strategy_name}** 策略交易 **{stock_name}**，")
    parts.append(f"**{total_ret_word} {ret}%**，折合年化收益约 **{annual}%**。\n\n")
    parts.append(f"期间最大回撤 **{dd}**，共交易 **{trades_n}** 次，胜率 **{win_rate}**。\n\n")
    parts.append(f"综合风险评级：**{risk_label}**")
    if "低" in risk_label:
        parts.append("，适合稳健型投资者。")
    elif "中" in risk_label:
        parts.append("，需要一定的风险承受能力。")
    elif "高" in risk_label:
        parts.append("，波动较大，仅适合进阶用户。")
    return "".join(parts)