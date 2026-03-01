import os
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

from plotly.subplots import make_subplots

# Import framework and strategies
from framework.engine import BacktestEngine
from framework.metrics import calculate_metrics
from strategies.strategy_1 import DynamicRebalanceStrategy
from strategies.strategy_2 import DeribitOptionStrategy

st.set_page_config(page_title="Crypto Backtest Dashboard", layout="wide")

# --- i18n Dictionary ---
TRANSLATIONS = {
    "en": {
        "title": "📈 Crypto Quantitative Strategy Backtesting Dashboard",
        "subtitle": "Interactive platform for evaluating custom crypto investment strategies.",
        "config": "Configuration",
        "lang_select": "Language / 语言",
        "choose_strategy": "Choose Strategy",
        "s1_name": "Strategy 1: Spot Rebalance (F&G)",
        "s2_name": "Strategy 2: Option Selling (IVP)",
        "initial_funds": "Initial Funds (USDT)",
        "s1_header": "Strategy 1: F&G Spot Dynamic Rebalance",
        "s1_desc1": "- Logic: Targets a BTC weight `D = 0.5 + 0.5 * (1 - C/100)`, where `C` is the 7-day moving average of the Fear and Greed index.",
        "s1_desc2": "- Automatic rebalancing triggered when weight drifts > threshold.",
        "s1_drift": "Rebalance Drift Threshold (%)",
        "run_sim": "Run Simulation",
        "running_s1": "Backtesting...",
        "s2_header": "Strategy 2: Deribit Options Seller (IVP, SKEW, DVOL)",
        "s2_desc1": "- Sells 3-day Put/Call options based on Deribit volatility indicators (dual-margin U & B combined).",
        "s2_desc2": "- Trades active when `IVP > threshold`.",
        "s2_desc3": "- Pricing simulated using built-in Black-Scholes module.",
        "ivp_thresh": "IVP Start Threshold (%)",
        "dvol_mult": "DVOL Option Strike Multiplier",
        "running_s2": "Backtesting...",
        "perf_metrics": "Performance Metrics",
        "abs_return": "Absolute Return",
        "ann_return": "Annualized Return",
        "max_dd": "Max Drawdown",
        "sharpe": "Sharpe Ratio",
        "equity_curve": "Equity Curve",
        "strat_net_val": "Strategy Net Value",
        "btc_hold": "Buy & Hold BTC (Scaled)",
        "plot_title": "Portfolio Backtest Performance",
        "date": "Date",
        "usdt_val": "USDT Value",
        "show_log": "Show Daily Portfolio Status Log",
        "load_data": "Loading Data...",
        "date_range": "Evaluation Period",
        "fng_index": "Fear & Greed Index (MA7)"
    },
    "zh": {
        "title": "📈 加密货币量化策略回测看板",
        "subtitle": "用于评估自定义加密货币投资策略的交互式平台。",
        "config": "参数配置",
        "lang_select": "Language / 语言",
        "choose_strategy": "选择策略",
        "s1_name": "策略 1: 现货动态再平衡 (F&G)",
        "s2_name": "策略 2: 期权卖方策略 (IVP)",
        "initial_funds": "初始资金 (USDT)",
        "s1_header": "策略 1: 基于恐慌贪婪指数的现货再平衡",
        "s1_desc1": "- 逻辑：计算 BTC 目标权重 `D = 0.5 + 0.5 * (1 - C/100)`，其中 `C` 为恐慌贪婪指数的7日均值。",
        "s1_desc2": "- 触发条件：当实际权重偏离目标权重超过设定的阈值时，自动买卖调仓。",
        "s1_drift": "调仓偏离度阈值 (%)",
        "run_sim": "运行回测",
        "running_s1": "正在测算中...",
        "s2_header": "策略 2: 基于 Deribit 指标的期权卖方 (IVP, SKEW, DVOL)",
        "s2_desc1": "- 根据 Deribit 波动率指标，自动卖出 3 日到期的 Put 或 Call 期权（支持 U本位 和 B本位 保证金混合）。",
        "s2_desc2": "- 当 `IVP > 阈值` 时处于活跃建仓状态。",
        "s2_desc3": "- 采用系统内置的 Black-Scholes 模块对无流动性快照的数据进行理论定价模拟。",
        "ivp_thresh": "IVP 启动阈值 (%)",
        "dvol_mult": "DVOL 行权价偏离倍率",
        "running_s2": "正在测算中...",
        "perf_metrics": "回测绩效指标",
        "abs_return": "绝对总收益",
        "ann_return": "年化收益率",
        "max_dd": "最大日回撤",
        "sharpe": "夏普比率",
        "equity_curve": "资金净值曲线",
        "strat_net_val": "策略总净值",
        "btc_hold": "持有 BTC 裸头寸 (按比例缩放)",
        "plot_title": "投资组合历史回测表现",
        "date": "日期",
        "usdt_val": "USDT 价值",
        "show_log": "展开每日持仓状态日志",
        "load_data": "正在加载数据源...",
        "date_range": "回测评估期间",
        "fng_index": "恐慌贪婪指数 (7日均值)"
    }
}

lang = st.sidebar.selectbox(TRANSLATIONS["en"]["lang_select"], ["en", "zh"], index=1, format_func=lambda x: "English" if x == "en" else "中文")
t = TRANSLATIONS[lang]
# -------------------------

st.title(t["title"])
st.markdown(t["subtitle"])

@st.cache_data
def load_data():
    btc_df = pd.read_csv('data/btc_daily.csv')
    fng_df = pd.read_csv('data/fng_daily.csv')
    dvol_df = pd.read_csv('data/dvol_daily.csv')
    
    # Pre-calculate for FNG
    fng_df['timestamp'] = pd.to_datetime(fng_df['timestamp'])
    fng_df = fng_df.sort_values('timestamp')
    fng_df['ma7'] = fng_df['value'].rolling(window=7).mean()

    # Convert timestamp column for other dataframes as well for date picker
    btc_df['timestamp'] = pd.to_datetime(btc_df['timestamp'])
    dvol_df['timestamp'] = pd.to_datetime(dvol_df['timestamp'])
    
    return btc_df, fng_df, dvol_df

with st.spinner(t["load_data"]):
    btc_df, fng_df, dvol_df = load_data()

st.sidebar.header(t["config"])
strategy_choice = st.sidebar.selectbox(t["choose_strategy"], [t["s1_name"], t["s2_name"]])
initial_cash = st.sidebar.number_input(t["initial_funds"], min_value=1000, value=10000, step=1000)

if strategy_choice == t["s1_name"]:
    st.header(t["s1_header"])
    st.markdown(f"{t['s1_desc1']}\n{t['s1_desc2']}")
    
    deviation = st.sidebar.slider(t["s1_drift"], 1, 10, 5, 1) / 100.0
    
    # Add date range picker for S1
    min_date = btc_df['timestamp'].min().date()
    max_date = btc_df['timestamp'].max().date()
    # Default to available range
    date_val_s1 = st.sidebar.date_input(
        t["date_range"], 
        value=(max_date.replace(year=max_date.year - 4) if max_date.year > 2024 else min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    if st.button(t["run_sim"]):
        if isinstance(date_val_s1, tuple) and len(date_val_s1) == 2:
            start_dt, end_dt = date_val_s1
            with st.spinner(t["running_s1"]):
                start_date = start_dt.strftime('%Y-%m-%d')
                end_date = end_dt.strftime('%Y-%m-%d')
                
                engine = BacktestEngine(start_date=start_date, end_date=end_date, initial_cash=initial_cash)
                engine.add_data('btc', btc_df)
                engine.add_data('fng', fng_df)
                
                strategy = DynamicRebalanceStrategy(deviation_threshold=deviation)
                engine.set_strategy(strategy)
                
                history = engine.run()
        else:
            st.warning("请选择一个完整的开始和结束日期 (Please select valid start and end dates).")
            
elif strategy_choice == t["s2_name"]:
    st.header(t["s2_header"])
    st.markdown(f"{t['s2_desc1']}\n{t['s2_desc2']}\n{t['s2_desc3']}")
    
    ivp_threshold = st.sidebar.slider(t["ivp_thresh"], 50.0, 95.0, 70.0, 1.0)
    dvol_mult = st.sidebar.slider(t["dvol_mult"], 1.0, 5.0, 2.5, 0.1)
    
    # Add date range picker for S2
    min_date_s2 = dvol_df['timestamp'].min().date()
    max_date_s2 = dvol_df['timestamp'].max().date()
    date_val_s2 = st.sidebar.date_input(
        t["date_range"], 
        value=(min_date_s2, max_date_s2),
        min_value=min_date_s2,
        max_value=max_date_s2
    )
    
    if st.button(t["run_sim"]):
        if isinstance(date_val_s2, tuple) and len(date_val_s2) == 2:
            start_dt, end_dt = date_val_s2
            with st.spinner(t["running_s2"]):
                start_date = start_dt.strftime('%Y-%m-%d')
                end_date = end_dt.strftime('%Y-%m-%d')
                
                engine = BacktestEngine(start_date=start_date, end_date=end_date, initial_cash=initial_cash)
                engine.add_data('btc', btc_df)
                engine.add_data('dvol', dvol_df)
                
                strategy = DeribitOptionStrategy(ivp_threshold=ivp_threshold, dvol_multiplier=dvol_mult, max_contract_days=3)
                engine.set_strategy(strategy)
                
                history = engine.run()
        else:
            st.warning("请选择一个完整的开始和结束日期 (Please select valid start and end dates).")

if 'history' in locals() and len(history) > 0:
    st.subheader(t["perf_metrics"])
    metrics = calculate_metrics(history, initial_cash=initial_cash)
    
    met1, met2, met3, met4 = st.columns(4)
    met1.metric(t["abs_return"], f"{metrics.get('total_return_%', 0):.2f}%")
    met2.metric(t["ann_return"], f"{metrics.get('annualized_return_%', 0):.2f}%")
    met3.metric(t["max_dd"], f"{metrics.get('max_drawdown_%', 0):.2f}%")
    met4.metric(t["sharpe"], f"{metrics.get('sharpe_ratio', 0):.2f}")
    
    st.subheader(t["equity_curve"])
    
    # Base normalization
    benchmark_baseline = history['close_price'].iloc[0]
    scaled_benchmark = history['close_price'] / benchmark_baseline * initial_cash

    # Initialize figure with secondary y-axis if Strategy 1
    if strategy_choice == t["s1_name"]:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
    else:
        fig = go.Figure()

    fig.add_trace(go.Scatter(x=history['date'], y=history['total_value'], mode='lines', name=t["strat_net_val"], line=dict(color='purple')), secondary_y=False if strategy_choice == t["s1_name"] else None)
    fig.add_trace(go.Scatter(x=history['date'], y=scaled_benchmark, mode='lines', name=t["btc_hold"], line=dict(color='orange', dash='dot')), secondary_y=False if strategy_choice == t["s1_name"] else None)
    
    # Add F&G indicator line on secondary axis for strategy 1
    if strategy_choice == t["s1_name"]:
        # We need to map the fng data to the history dates
        # fng_df is in the global scope but was queried early. Instead, let's extract it from engine data.
        # But we already have the global fng_df object accessible here which is totally fine since Streamlit linear execution
        merged_history = pd.merge(history, fng_df[['timestamp', 'ma7']], left_on='date', right_on='timestamp', how='left')
        fig.add_trace(
            go.Scatter(x=merged_history['date'], y=merged_history['ma7'], mode='lines', name=t["fng_index"], line=dict(color='cyan', dash='dashdot', width=1.5), opacity=0.4),
            secondary_y=True,
        )
        fig.update_yaxes(title_text=t["fng_index"], secondary_y=True, range=[0, 100], showgrid=False)

    fig.update_layout(
        title=t["plot_title"],
        xaxis_title=t["date"],
        yaxis_title=t["usdt_val"],
        hovermode="x unified",
        template="plotly_dark"
    )
    st.plotly_chart(fig, use_container_width=True)
    
    with st.expander(t["show_log"]):
        st.dataframe(history.tail(100))
