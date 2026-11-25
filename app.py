"""Interactive dashboard: streamlit run app.py

All calculations call the research functions in ``src/``; this file only handles presentation.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml
from plotly.subplots import make_subplots

from src import correlation as corr
from src import robustness as rob
from src.backtest import extract_trades, run_strategy_set
from src.data_loader import load_all
from src.metrics import annual_returns, performance_table
from src.preprocessing import build_datasets
from src.strategies import STRATEGY_NAMES, StrategyParams, build_strategy_frame, warmup_end
from src.weekly import build_weekly_panel, data_checks, largest_moves, robust_standardize
from src.visualization import (BENCHMARK_COLORS, BENCHMARK_LABELS, INK, REGION_COLORS, REGION_LABELS,
                               STRATEGY_COLORS, STRATEGY_LABELS, normalize_to_100)

ROOT = Path(__file__).resolve().parent
LAYOUT = dict(template="plotly_white", font=dict(family="Inter, DejaVu Sans, sans-serif", size=13, color=INK),
              margin=dict(l=10, r=10, t=50, b=10), hovermode="x unified",
              legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))

st.set_page_config(page_title="Maritime Flow Alpha", layout="wide")


@st.cache_data(show_spinner="Loading cached data ...")
def load_data():
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    datasets = build_datasets(load_all(config, ROOT), config)
    return config, datasets


@st.cache_data(show_spinner="Computing signals ...")
def strategy_frame(region, benchmark, vol_window, zscore_window, ma_short, ma_long, mode, instrument):
    config, datasets = load_data()
    prices = datasets["etf"] if instrument == "ETF proxy" else datasets["prices"]
    params = StrategyParams.from_config(config, vol_window=vol_window, zscore_window=zscore_window,
                                        ma_short=ma_short, ma_long=ma_long, mode=mode)
    return build_strategy_frame(datasets["traffic"], prices, region, benchmark, params, config)


config, datasets = load_data()
traffic, prices = datasets["traffic"], datasets["prices"]
measure = config["traffic"]["measure"]

st.sidebar.title("Maritime Flow Alpha")
page = st.sidebar.radio("Page", ["Weekly data foundation", "Market overview", "Volatility and correlation", "Strategy backtest",
                                 "Robustness analysis"])
st.sidebar.caption("Spot-price results are theoretical (FRED spot assessments are not tradable). "
                   "Maritime data enter signals only after their weekly publication.")
regions = list(config["data"]["chokepoints"])
benchmarks = list(config["data"]["fred_series"])


def fmt(table: pd.DataFrame) -> pd.DataFrame:
    view = table.copy()
    percent = ["total_return", "cagr", "annual_volatility", "max_drawdown", "win_rate", "exposure"]
    for col in view.columns:
        if col in percent:
            view[col] = view[col].astype(float).map(lambda v: f"{v:.1%}" if pd.notna(v) else "n/a")
        elif col in ("sharpe", "sharpe_se", "sortino", "calmar", "profit_factor", "annual_turnover", "avg_holding_days"):
            view[col] = view[col].astype(float).map(lambda v: f"{v:.2f}" if pd.notna(v) else "n/a")
        elif col in ("total_costs_usd", "final_equity"):
            view[col] = view[col].astype(float).map(lambda v: f"{v:,.0f}")
    view.index = [STRATEGY_LABELS.get(i, i) for i in view.index]
    return view


# ---------------------------------------------------------------------------- Weekly data foundation
if page == "Weekly data foundation":
    st.header("Weekly data foundation")
    st.caption("Week = Saturday to Friday. Tanker = sum of the 7 daily transits; oil = last close of the week "
               "(Friday close to Friday close covers the same 7 days). Log change: +0.10 = +10.5 %, -0.10 = -9.5 %.")
    c = st.columns(4)
    region = c[0].selectbox("Chokepoint", regions, format_func=REGION_LABELS.get)
    benchmark = c[1].selectbox("Benchmark", benchmarks, format_func=BENCHMARK_LABELS.get)
    weekly_measure = c[2].selectbox("Tanker measure", ["n_tanker", "capacity_tanker"],
                                    format_func={"n_tanker": "Transit count", "capacity_tanker": "Est. tonnage"}.get)
    scaling = c[3].radio("Scale", ["Raw log change", "Robust-standardized"], horizontal=False)
    panel = build_weekly_panel(traffic[f"{region}_{weekly_measure}"], prices[benchmark],
                               low_count_threshold=50 if weekly_measure == "n_tanker" else 0)
    c = st.columns([3, 1, 1])
    first, last = panel.index.min().date(), panel.index.max().date()
    window = c[0].slider("Weeks shown", min_value=first, max_value=last, value=(first, last), format="YYYY-MM")
    show_tanker = c[1].checkbox("Tanker", value=True)
    show_oil = c[2].checkbox("Oil", value=True)
    view = panel.loc[str(window[0]):str(window[1])]
    scale = robust_standardize if scaling.startswith("Robust") else (lambda x: x)

    fig = go.Figure()
    for week_end in view.index[view["low_count"]]:
        fig.add_vrect(x0=week_end - pd.Timedelta(days=6), x1=week_end, fillcolor="#efefef", line_width=0, layer="below")
    if show_tanker:
        fig.add_trace(go.Scatter(x=view.index, y=scale(panel["dlog_tanker"]).loc[view.index], name=f"{REGION_LABELS[region]} tankers",
                                 line=dict(color=REGION_COLORS[region], width=1.6),
                                 customdata=view[["transits"]], hovertemplate="%{y:.3f} (%{customdata[0]:,.0f} this week)"))
    if show_oil:
        fig.add_trace(go.Scatter(x=view.index, y=scale(panel["dlog_oil"]).loc[view.index], name=BENCHMARK_LABELS[benchmark],
                                 line=dict(color=INK, width=1.6),
                                 customdata=view[["close"]], hovertemplate="%{y:.3f} (close %{customdata[0]:.2f})"))
    fig.update_layout(height=460, title="Weekly log changes (grey weeks: < 50 transits, mostly counting noise)",
                      yaxis_title="Robust std. deviations" if scaling.startswith("Robust") else "Log change", **LAYOUT)
    st.plotly_chart(fig, width="stretch")

    fig = go.Figure()
    base = view.index[0]
    if show_tanker:
        cum = view["dlog_tanker"].fillna(0).cumsum() - view["dlog_tanker"].fillna(0).iloc[0]
        fig.add_trace(go.Scatter(x=view.index, y=cum, name=f"{REGION_LABELS[region]} tankers",
                                 line=dict(color=REGION_COLORS[region], width=2)))
    if show_oil:
        cum = view["dlog_oil"].fillna(0).cumsum() - view["dlog_oil"].fillna(0).iloc[0]
        fig.add_trace(go.Scatter(x=view.index, y=cum, name=BENCHMARK_LABELS[benchmark], line=dict(color=INK, width=2)))
    fig.update_layout(height=380, title=f"Accumulated log change since {base:%d %b %Y} (+0.69 = doubled, -0.69 = halved)",
                      yaxis_title="Cumulative log change", **LAYOUT)
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns([1, 2])
    lag = c1.select_slider("Oil change measured ... weeks later", options=[0, 1, 2, 3, 4], value=0)
    exclude_low = c1.checkbox("Hide weeks with < 50 transits", value=True)
    data = pd.DataFrame({"x": view["dlog_tanker"], "y": panel["dlog_oil"].shift(-lag).loc[view.index],
                         "low": view["low_count"]}).dropna()
    if exclude_low:
        data = data[~data["low"].astype(bool)]
    r = data["x"].corr(data["y"]) if len(data) > 2 else float("nan")
    c1.metric("Correlation r", f"{r:.2f}", help="About +-0.10 is indistinguishable from zero with ~400 weeks.")
    c1.metric("Weeks", f"{len(data)}")
    fig = go.Figure(go.Scatter(x=data["x"], y=data["y"], mode="markers", text=data.index.strftime("%d %b %Y"),
                               marker=dict(color=REGION_COLORS[region], size=7, opacity=0.6),
                               hovertemplate="week to %{text}<br>tanker %{x:.3f}<br>oil %{y:.3f}<extra></extra>"))
    fig.update_layout(height=420, xaxis_title="Tanker weekly log change", yaxis_title=f"{BENCHMARK_LABELS[benchmark]} weekly log change",
                      title="One dot per week: a tilted cloud would mean a relationship",
                      **{k: v for k, v in LAYOUT.items() if k != "hovermode"})
    c2.plotly_chart(fig, width="stretch")

    st.subheader("Data checks")
    checks = data_checks(panel, traffic[f"{region}_{weekly_measure}"], prices[benchmark])
    st.dataframe(pd.Series(checks, name="value").astype(str), width="stretch")
    c1, c2 = st.columns(2)
    c1.write("Largest weekly tanker moves")
    c1.dataframe(largest_moves(panel, "dlog_tanker").round(3), width="stretch")
    c2.write("Largest weekly oil moves")
    c2.dataframe(largest_moves(panel, "dlog_oil").round(3), width="stretch")
    st.download_button("Download weekly data (CSV)", panel.to_csv().encode("utf-8"),
                       file_name=f"weekly_{region}_{benchmark}.csv", mime="text/csv")

# ------------------------------------------------------------------------------------ Market overview
elif page == "Market overview":
    st.header("Market overview")
    c1, c2, c3 = st.columns([2, 2, 1])
    date_range = c1.date_input("Date range", (traffic.index.min().date(), traffic.index.max().date()),
                               min_value=traffic.index.min().date(), max_value=traffic.index.max().date())
    chosen = c2.multiselect("Chokepoints", regions, default=regions, format_func=REGION_LABELS.get)
    smoothing = c3.selectbox("Smoothing (days)", [1, 7, 14, 30], index=1)
    if len(date_range) != 2 or not chosen:
        st.stop()
    start, end = map(pd.Timestamp, date_range)

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("Tanker transits per day", "Spot price, USD per barrel"))
    for region in chosen:
        series = traffic[f"{region}_{measure}"].rolling(smoothing, min_periods=smoothing).mean().loc[start:end]
        fig.add_trace(go.Scatter(x=series.index, y=series, name=REGION_LABELS[region],
                                 line=dict(color=REGION_COLORS[region], width=2)), row=1, col=1)
    for benchmark in benchmarks:
        series = prices[benchmark].dropna().loc[start:end]
        fig.add_trace(go.Scatter(x=series.index, y=series, name=BENCHMARK_LABELS[benchmark],
                                 line=dict(color=BENCHMARK_COLORS[benchmark], width=2)), row=2, col=1)
    fig.update_layout(height=620, **LAYOUT)
    st.plotly_chart(fig, width="stretch")

    st.subheader("Indexed comparison (start of range = 100)")
    benchmark = st.radio("Benchmark", benchmarks, format_func=BENCHMARK_LABELS.get, horizontal=True)
    fig = go.Figure()
    for region in chosen:
        series = traffic[f"{region}_{measure}"].rolling(max(smoothing, 7), min_periods=max(smoothing, 7)).mean().loc[start:end]
        fig.add_trace(go.Scatter(x=series.index, y=normalize_to_100(series), name=f"{REGION_LABELS[region]} tankers",
                                 line=dict(color=REGION_COLORS[region], width=2)))
    price = prices[benchmark].dropna().loc[start:end]
    fig.add_trace(go.Scatter(x=price.index, y=normalize_to_100(price), name=BENCHMARK_LABELS[benchmark],
                             line=dict(color=INK, width=1.5)))
    fig.update_layout(height=420, yaxis_title="Index", **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    st.caption("Source: UN Global Platform; IMF PortWatch (portwatch.imf.org); U.S. EIA via FRED.")

# ------------------------------------------------------------------------------- Volatility and correlation
elif page == "Volatility and correlation":
    st.header("Volatility and correlation")
    c1, c2, c3, c4 = st.columns(4)
    region = c1.selectbox("Chokepoint", regions, format_func=REGION_LABELS.get)
    benchmark = c2.selectbox("Benchmark", benchmarks, format_func=BENCHMARK_LABELS.get)
    vol_window = c3.select_slider("Volatility window", [5, 7, 14, 21, 30], value=config["strategy"]["vol_window"])
    z_window = c4.select_slider("Z-score window", [30, 60, 90, 180], value=config["strategy"]["zscore_window"])
    frame = strategy_frame(region, benchmark, vol_window, z_window, config["strategy"]["ma_short"],
                           config["strategy"]["ma_long"], "long_cash", "Spot (FRED)")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=frame.index, y=frame["tanker_vol_z"], name=f"{REGION_LABELS[region]} tanker volatility (Z)",
                             line=dict(color=REGION_COLORS[region], width=1.5)))
    fig.add_trace(go.Scatter(x=frame.index, y=frame["oil_vol_z"], name=f"{BENCHMARK_LABELS[benchmark]} volatility (Z)",
                             line=dict(color=INK, width=1.2)))
    crosses = frame.index[frame["signal_A"].diff() > 0]
    fig.add_trace(go.Scatter(x=crosses, y=frame.loc[crosses, "tanker_vol_z"], mode="markers", name="Crossing above",
                             marker=dict(symbol="triangle-up", size=9, color=REGION_COLORS[region],
                                         line=dict(color="white", width=1))))
    fig.update_layout(height=430, yaxis_title="Rolling Z-score", title="Standardized rolling volatility", **LAYOUT)
    st.plotly_chart(fig, width="stretch")

    inputs = corr.lead_lag_inputs(traffic, prices, region, benchmark, measure, vol_window, z_window)
    relation = st.radio("Relation", ["Flow change vs oil return", "Tanker vol Z vs oil vol Z"], horizontal=True)
    x, y = (("flow_change", "oil_return") if relation.startswith("Flow") else ("tanker_vol_z", "oil_vol_z"))
    c1, c2 = st.columns(2)
    max_lag = c1.slider("Maximum lag (trading days)", 5, 60, config["indicators"]["max_lag"])
    roll = c2.slider("Rolling correlation window", 30, 250, config["indicators"]["rolling_corr_window"])
    ccf = corr.cross_correlation(inputs[x], inputs[y], max_lag)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=ccf.index, y=ccf["correlation"], name="corr(tanker_t, oil_t+k)",
                         marker_color=[REGION_COLORS[region] if k > 0 else "#9c9c9c" for k in ccf.index]))
    fig.add_trace(go.Scatter(x=ccf.index, y=ccf["band"], name="95 % band (i.i.d.)", line=dict(color="#9c9c9c", dash="dot")))
    fig.add_trace(go.Scatter(x=ccf.index, y=-ccf["band"], showlegend=False, line=dict(color="#9c9c9c", dash="dot")))
    fig.update_layout(height=380, xaxis_title="Lag k (k > 0: tanker series leads)", title="Lead-lag cross-correlation", **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    rolling = corr.rolling_correlation(inputs[x], inputs[y], roll)
    fig = go.Figure(go.Scatter(x=rolling.index, y=rolling, line=dict(color=REGION_COLORS[region], width=1.5),
                               name="Rolling correlation"))
    fig.update_layout(height=320, yaxis_title="Pearson correlation", title=f"{roll}-day rolling correlation", **LAYOUT)
    st.plotly_chart(fig, width="stretch")
    stats = corr.correlation_summary(inputs[x], inputs[y])
    st.write(pd.DataFrame([stats]).round(4))
    st.caption("Correlation is not causation. p_adj uses an autocorrelation-adjusted effective sample size.")

# ------------------------------------------------------------------------------------- Strategy backtest
elif page == "Strategy backtest":
    st.header("Strategy backtest")
    c = st.columns(5)
    region = c[0].selectbox("Chokepoint", regions, format_func=REGION_LABELS.get)
    benchmark = c[1].selectbox("Benchmark", benchmarks, format_func=BENCHMARK_LABELS.get)
    strategy = c[2].selectbox("Strategy", list(STRATEGY_NAMES), format_func=STRATEGY_NAMES.get)
    mode = c[3].selectbox("Mode", ["long_cash", "long_short"])
    instruments = ["Spot (FRED)"] + (["ETF proxy"] if "etf" in datasets else [])
    instrument = c[4].selectbox("Instrument", instruments)
    c = st.columns(7)
    capital = c[0].number_input("Initial capital (USD)", 1000, 10_000_000, int(config["backtest"]["initial_capital"]), step=1000)
    vol_window = c[1].number_input("Vol window", 2, 60, config["strategy"]["vol_window"])
    z_window = c[2].number_input("Z-score window", 10, 365, config["strategy"]["zscore_window"])
    ma_short = c[3].number_input("Short MA (days)", 2, 60, config["strategy"]["ma_short"])
    ma_long = c[4].number_input("Long MA (days)", 5, 250, config["strategy"]["ma_long"])
    cost = c[5].number_input("Cost (bp)", 0.0, 100.0, float(config["backtest"]["cost_bps"]))
    delay = c[6].number_input("Execution delay (days)", 1, 20, config["backtest"]["execution_delay"])
    if instrument == "ETF proxy" and benchmark not in datasets["etf"]:
        st.error(f"No ETF price file for {BENCHMARK_LABELS[benchmark]} - see data/README.md.")
        st.stop()
    if ma_short >= ma_long:
        st.error("The short moving average must be shorter than the long one.")
        st.stop()

    frame = strategy_frame(region, benchmark, int(vol_window), int(z_window), int(ma_short), int(ma_long), mode, instrument)
    start = warmup_end(frame)
    kwargs = rob.backtest_kwargs(config, cost_bps=cost, execution_delay=int(delay), initial_capital=float(capital))
    results = run_strategy_set(frame, start=start, **kwargs)
    chosen = {name: results[name] for name in (strategy, "Buy & hold", "Cash")}

    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.4, 0.35, 0.25],
                        subplot_titles=("Price and position", "Equity (USD)", "Drawdown"))
    view = frame.loc[start:]
    fig.add_trace(go.Scatter(x=view.index, y=view["price"], name="Price", line=dict(color=BENCHMARK_COLORS[benchmark])), 1, 1)
    position = results[strategy]["position"]
    changes = position.diff().fillna(position)
    for direction, symbol, color in ((1, "triangle-up", REGION_COLORS["hormuz"]), (-1, "triangle-down", INK)):
        points = changes.index[changes * direction > 0]
        fig.add_trace(go.Scatter(x=points, y=view.loc[points, "price"], mode="markers",
                                 name="Position increase" if direction > 0 else "Position decrease",
                                 marker=dict(symbol=symbol, size=8, color=color)), 1, 1)
    for name, result in chosen.items():
        fig.add_trace(go.Scatter(x=result.index, y=result["equity"], name=STRATEGY_LABELS[name],
                                 line=dict(color=STRATEGY_COLORS[name], width=2 if name == strategy else 1.2)), 2, 1)
        if name != "Cash":
            fig.add_trace(go.Scatter(x=result.index, y=result["drawdown"] * 100, showlegend=False,
                                     name=f"{STRATEGY_LABELS[name]} drawdown",
                                     line=dict(color=STRATEGY_COLORS[name], width=1)), 3, 1)
    fig.update_yaxes(title_text="USD/bbl" if instrument.startswith("Spot") else "USD", row=1)
    fig.update_yaxes(title_text="%", row=3)
    fig.update_layout(height=820, **LAYOUT)
    st.plotly_chart(fig, width="stretch")

    table = performance_table(results, float(capital), kwargs["cash_rate_annual"], kwargs["periods_per_year"])
    st.subheader("Performance (all strategies, same window)")
    st.dataframe(fmt(table), width="stretch")
    st.subheader("Annual returns")
    st.dataframe(annual_returns(results).map(lambda v: f"{v:.1%}"), width="stretch")
    st.subheader("Trade history")
    st.dataframe(extract_trades(results[strategy]), width="stretch")
    if instrument.startswith("Spot"):
        st.warning("Spot-price backtest: a theoretical proxy, not an executable investment return.")

# ------------------------------------------------------------------------------------ Robustness analysis
else:
    st.header("Robustness analysis")
    c1, c2, c3 = st.columns(3)
    region = c1.selectbox("Chokepoint", regions, format_func=REGION_LABELS.get)
    benchmark = c2.selectbox("Benchmark", benchmarks, format_func=BENCHMARK_LABELS.get)
    strategy = c3.selectbox("Strategy for the grid", ["A", "C"], format_func=STRATEGY_NAMES.get)
    frame = strategy_frame(region, benchmark, config["strategy"]["vol_window"], config["strategy"]["zscore_window"],
                           config["strategy"]["ma_short"], config["strategy"]["ma_long"], "long_cash", "Spot (FRED)")
    start = warmup_end(frame)
    windows = rob.split_windows(config["splits"], start, frame.index[-1])

    st.subheader("In-sample vs out-of-sample (default parameters, fixed before testing)")
    splits = rob.split_performance(frame, windows, config)
    pivot = splits.pivot(index="strategy", columns="split", values="sharpe")[list(windows)]
    st.dataframe(pivot.rename(index=STRATEGY_LABELS).style.format("{:.2f}", na_rep="n/a"), width="stretch")

    st.subheader("Parameter sensitivity (Sharpe ratio; holdout excluded)")
    selection = {k: v for k, v in windows.items() if k != "holdout"}

    @st.cache_data(show_spinner="Running the parameter grid ...")
    def grid(region, benchmark, strategy):
        return rob.parameter_grid(datasets, region, benchmark, config, config["robustness"]["vol_windows"],
                                  config["robustness"]["zscore_windows"], selection, strategy=strategy)

    grids = grid(region, benchmark, strategy)
    columns = st.columns(len(grids))
    for column, (split, table) in zip(columns, grids.items()):
        limit = max(float(table.abs().max().max()), 0.1)
        fig = go.Figure(go.Heatmap(z=table.values, x=[str(c) for c in table.columns], y=[str(i) for i in table.index],
                                   colorscale=[[0, "#0f4a96"], [0.5, "#efefef"], [1, "#a51d1d"]], zmin=-limit, zmax=limit,
                                   text=table.round(2).values, texttemplate="%{text}", colorbar=dict(title="Sharpe")))
        fig.update_layout(height=360, title=split, xaxis_title="Z-score window", yaxis_title="Volatility window",
                          **{k: v for k, v in LAYOUT.items() if k != "hovermode"})
        column.plotly_chart(fig, width="stretch")

    st.subheader("Transaction cost and execution delay sensitivity (full period)")
    costs = rob.cost_sensitivity(frame, config["robustness"]["cost_bps"], start, frame.index[-1], config)
    delays = rob.delay_sensitivity(frame, config["robustness"]["execution_delays"], start, frame.index[-1], config)
    c1, c2 = st.columns(2)
    for column, table, label in ((c1, costs, "Cost (bp)"), (c2, delays, "Execution delay (days)")):
        fig = go.Figure([go.Scatter(x=[str(i) for i in table.index], y=table[key], name=STRATEGY_LABELS[key],
                                    mode="lines+markers", line=dict(color=STRATEGY_COLORS[key])) for key in table.columns])
        fig.update_layout(height=340, xaxis_title=label, yaxis_title="Sharpe", **LAYOUT)
        column.plotly_chart(fig, width="stretch")

    st.subheader("Subperiod performance (calendar years)")
    results = run_strategy_set(frame, start=start, **rob.backtest_kwargs(config))
    st.dataframe(annual_returns(results).rename(columns=STRATEGY_LABELS).style.format("{:.1%}"), width="stretch")
