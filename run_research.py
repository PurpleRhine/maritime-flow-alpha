"""End-to-end research pipeline: data -> indicators -> EDA -> strategies -> robustness -> outputs.

Usage:  python run_research.py [--config config.yaml] [--refresh]
"""

from __future__ import annotations

import argparse
import itertools
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # file output only; works without a display on every OS
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from src import correlation as corr  # noqa: E402
from src import robustness as rob
from src import visualization as viz
from src.backtest import extract_trades, run_strategy_set
from src.data_loader import load_all, read_meta
from src.metrics import annual_returns, performance_table
from src.preprocessing import build_datasets, data_quality_report
from src.strategies import STRATEGY_NAMES, StrategyParams, build_strategy_frame, warmup_end

ROOT = Path(__file__).resolve().parent
REGIONS = ("hormuz", "bab_el_mandeb")
BENCHMARKS = ("brent", "wti")
PAIR_LABEL = {(r, b): f"{viz.REGION_LABELS[r]} / {viz.BENCHMARK_LABELS[b]}" for r in REGIONS for b in BENCHMARKS}


def load_config(path: Path) -> dict:
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def write_table(frame: pd.DataFrame, name: str, tables_dir: Path, index: bool = True) -> None:
    tables_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(tables_dir / f"{name}.csv", index=index, float_format="%.6g")


def fmt_pct(value: float, digits: int = 1) -> str:
    return "n/a" if pd.isna(value) else f"{value * 100:.{digits}f} %"


def fmt_num(value: float, digits: int = 2) -> str:
    return "n/a" if pd.isna(value) else f"{value:.{digits}f}"


def headline_table(table: pd.DataFrame) -> pd.DataFrame:
    """Compact, human-readable performance table for markdown output."""
    view = pd.DataFrame(index=table.index)
    view["Total return"] = table["total_return"].map(fmt_pct)
    view["CAGR"] = table["cagr"].map(fmt_pct)
    view["Ann. vol"] = table["annual_volatility"].map(fmt_pct)
    view["Sharpe (SE)"] = [f"{fmt_num(s)} ({fmt_num(se)})" for s, se in zip(table["sharpe"], table["sharpe_se"])]
    view["Sortino"] = table["sortino"].map(fmt_num)
    view["Max DD"] = table["max_drawdown"].map(fmt_pct)
    view["Calmar"] = table["calmar"].map(fmt_num)
    view["Trades"] = table["completed_trades"].astype(int)
    view["Win rate"] = table["win_rate"].map(fmt_pct)
    view["Profit factor"] = table["profit_factor"].map(fmt_num)
    view["Avg hold (d)"] = table["avg_holding_days"].map(lambda v: fmt_num(v, 1))
    view["Exposure"] = table["exposure"].map(fmt_pct)
    view["Turnover/yr"] = table["annual_turnover"].map(lambda v: fmt_num(v, 1))
    view["Costs (USD)"] = table["total_costs_usd"].map(lambda v: f"{v:,.0f}")
    view.index = [viz.STRATEGY_LABELS.get(name, name) for name in view.index]
    return view


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config.yaml"))
    parser.add_argument("--refresh", action="store_true", help="re-download all raw data")
    args = parser.parse_args()
    config = load_config(Path(args.config))
    if args.refresh:
        config["data"]["refresh"] = True
    out = config["output"]
    figures_dir, tables_dir = ROOT / out["figures_dir"], ROOT / out["tables_dir"]
    save = lambda fig, name: viz.save_figure(fig, name, figures_dir, out["dpi"], out["svg"])  # noqa: E731
    measure = config["traffic"]["measure"]
    capital = config["backtest"]["initial_capital"]
    periods = config["backtest"]["trading_days_per_year"]

    # 1-2. Data -------------------------------------------------------------------------------
    print("[1/9] loading data")
    raw = load_all(config, ROOT)
    datasets = build_datasets(raw, config)
    traffic, prices = datasets["traffic"], datasets["prices"]
    processed_dir = ROOT / config["data"]["processed_dir"]
    processed_dir.mkdir(parents=True, exist_ok=True)
    traffic.to_csv(processed_dir / "maritime_calendar_daily.csv")
    prices.to_csv(processed_dir / "oil_prices_trading_days.csv")
    merged = traffic.join(prices, how="left")
    merged["is_trading_day_brent"] = merged["brent"].notna()
    merged["is_trading_day_wti"] = merged["wti"].notna()
    merged.to_csv(processed_dir / "merged_calendar_daily.csv")
    quality = data_quality_report(datasets)
    write_table(quality, "data_quality", tables_dir, index=False)
    # Descriptive statistics of the maritime series (mean transits per day: Hormuz about 46, Bab el-Mandeb 17)
    write_table(traffic.describe().round(1).rename_axis("statistic"), "traffic_summary_statistics", tables_dir)
    # Quarterly mean tanker transits. The structural breaks are visible without any model: Bab el-Mandeb
    # roughly halves from Q1 2024 (Red Sea attacks), Hormuz collapses from March 2026.
    quarterly = traffic.filter(like="n_tanker").resample("QE").mean().round(1)
    quarterly.index.name = "quarter_end"
    write_table(quarterly, "quarterly_tanker_transits", tables_dir)
    sources = []
    for name in ["portwatch_chokepoints.csv", "fred_DCOILBRENTEU.csv", "fred_DCOILWTICO.csv", "gpr_daily.xls",
                 "etf_BNO.csv", "etf_USO.csv"]:
        meta = read_meta(ROOT / config["data"]["raw_dir"] / name)
        if meta:
            sources.append({"file": name, "source": meta.get("source"), "retrieved_utc": meta.get("retrieved_utc"),
                            "coverage": " to ".join(map(str, meta.get("coverage", []))) or "see file",
                            "license": meta.get("license")})
    write_table(pd.DataFrame(sources), "data_sources", tables_dir, index=False)

    # 3. Indicators and strategy frames ----------------------------------------------------------
    print("[2/9] indicators and signals")
    params = StrategyParams.from_config(config)
    frames = {(r, b): build_strategy_frame(traffic, prices, r, b, params, config) for r in REGIONS for b in BENCHMARKS}
    evaluation_start = max(warmup_end(frame) for frame in frames.values())
    last_date = prices.index.max()
    windows = rob.split_windows(config["splits"], evaluation_start, last_date)
    primary = (config["primary"]["region"], config["primary"]["benchmark"])

    # 4. Exploratory charts ---------------------------------------------------------------------
    print("[3/9] exploratory figures")
    hormuz_event = next(e for e in config["events"] if "Hormuz" in e["name"])
    save(viz.plot_hero(traffic, prices, "2025-09-01", hormuz_event["markers"], measure), "00_hormuz_2026_disruption")
    save(viz.plot_tanker_traffic(traffic, measure), "01_tanker_traffic")
    save(viz.plot_oil_prices(prices), "02_oil_prices")
    save(viz.plot_normalized_comparison(traffic, prices, measure), "03_normalized_comparison")
    save(viz.plot_rolling_averages(traffic, prices, config["indicators"]["ma_windows"], measure), "04_rolling_averages")
    save(viz.plot_volatility_comparison(frames[primary], *primary), "05_volatility_zscores")
    save(viz.plot_event_studies(traffic, prices, config["events"], measure), "09_event_studies")

    # 5. Correlation and lead-lag ---------------------------------------------------------------------
    print("[4/9] correlation and lead-lag analysis")
    ind = config["indicators"]
    inputs = {pair: corr.lead_lag_inputs(traffic, prices, *pair, measure, ind["vol_window"], ind["zscore_window"])
              for pair in frames}
    rows = []
    samples = {"full": (None, None), "pre-2026": (None, "2025-12-31")}  # 2026 Hormuz shock as an outlier check
    for (pair, full_data), (sample, (s_start, s_end)) in itertools.product(inputs.items(), samples.items()):
        data = full_data.loc[s_start:s_end]
        for relation, (x, y) in {"levels (7d mean traffic vs price)": ("traffic_level", "price"),
                                 "flow change vs return": ("flow_change", "oil_return"),
                                 "tanker vol Z vs oil vol Z": ("tanker_vol_z", "oil_vol_z")}.items():
            stats = corr.correlation_summary(data[x], data[y])
            ccf = corr.cross_correlation(data[x], data[y], ind["max_lag"])
            ccf_no_zero = ccf.drop(index=0)
            best_lag = ccf_no_zero["correlation"].abs().idxmax()
            rows.append({"pair": PAIR_LABEL[pair], "sample": sample, "relation": relation, **stats,
                         "max_abs_ccf_lag": int(best_lag), "max_abs_ccf": ccf.loc[best_lag, "correlation"],
                         "ccf_band": ccf.loc[best_lag, "band"],
                         "lags_outside_band_positive": int((ccf.loc[1:, "correlation"].abs() > ccf.loc[1:, "band"]).sum())})
    correlation_table = pd.DataFrame(rows)
    write_table(correlation_table, "correlations", tables_dir, index=False)

    flow_matrix = corr.lead_lag_matrix({PAIR_LABEL[p]: (d["flow_change"], d["oil_return"]) for p, d in inputs.items()},
                                       ind["max_lag"])
    vol_matrix = corr.lead_lag_matrix({PAIR_LABEL[p]: (d["tanker_vol_z"], d["oil_vol_z"]) for p, d in inputs.items()},
                                      ind["max_lag"])
    write_table(flow_matrix, "lead_lag_flow_vs_returns", tables_dir)
    write_table(vol_matrix, "lead_lag_vol_vs_vol", tables_dir)
    primary_inputs = inputs[primary]
    save(viz.plot_cross_correlation({
        "Flow change vs oil return": corr.cross_correlation(primary_inputs["flow_change"], primary_inputs["oil_return"], ind["max_lag"]),
        "Tanker vol Z vs oil vol Z": corr.cross_correlation(primary_inputs["tanker_vol_z"], primary_inputs["oil_vol_z"], ind["max_lag"]),
    }, f"Lead-lag cross-correlation: {PAIR_LABEL[primary]}"), "07_cross_correlation")
    combined_matrix = pd.concat([flow_matrix.rename(index=lambda i: f"{i}: flow vs return"),
                                 vol_matrix.rename(index=lambda i: f"{i}: vol Z vs vol Z")])
    save(viz.plot_lead_lag_heatmap(combined_matrix, "Cross-correlation by chokepoint, benchmark and lag"),
         "08_lead_lag_heatmap")
    save(viz.plot_rolling_correlation({
        f"{viz.REGION_LABELS[r]} flow change vs Brent return":
            corr.rolling_correlation(inputs[(r, "brent")]["flow_change"], inputs[(r, "brent")]["oil_return"], ind["rolling_corr_window"])
        for r in REGIONS}, f"{ind['rolling_corr_window']}-day rolling correlation of tanker flow changes and Brent returns"),
        "07b_rolling_correlation")

    gpr_tables = []
    if "gpr" in datasets:
        regime = rob.gpr_regime(datasets["gpr"]["GPRD"], ind["gpr_smoothing"], ind["gpr_quantile"], ind["gpr_quantile_window"])
        for (pair, full_data), (sample, (s_start, s_end)) in itertools.product(inputs.items(), samples.items()):
            data = full_data.loc[s_start:s_end]
            for relation, (x, y) in {"flow change vs return": ("flow_change", "oil_return"),
                                     "tanker vol Z vs oil vol Z": ("tanker_vol_z", "oil_vol_z")}.items():
                table = corr.regime_correlations(data[x], data[y], regime)
                table.insert(0, "relation", relation)
                table.insert(0, "sample", sample)
                table.insert(0, "pair", PAIR_LABEL[pair])
                gpr_tables.append(table.rename_axis("regime").reset_index())
        write_table(pd.concat(gpr_tables), "gpr_regime_correlations", tables_dir, index=False)

    # 6. Strategies ------------------------------------------------------------------------------------
    print("[5/9] backtests")
    kwargs = rob.backtest_kwargs(config)
    full_results = {pair: run_strategy_set(frame, start=evaluation_start, **kwargs) for pair, frame in frames.items()}
    primary_results = full_results[primary]
    primary_table = performance_table(primary_results, capital, kwargs["cash_rate_annual"], periods)
    write_table(primary_table, "performance_primary_full_period", tables_dir)
    for key in STRATEGY_NAMES:
        write_table(extract_trades(primary_results[key]), f"trades_{key}_primary", tables_dir, index=False)
    for pair, results in full_results.items():
        write_table(pd.DataFrame({name: r["equity"] for name, r in results.items()}), f"equity_{pair[0]}_{pair[1]}", tables_dir)
    yearly = annual_returns(primary_results)
    write_table(yearly, "annual_returns_primary", tables_dir)

    holdout_start = windows["holdout"][0] if "holdout" in windows else evaluation_start
    save(viz.plot_crossover_signals(frames[primary], primary_results["A"], *primary, str(holdout_start.date())),
         "06_crossover_signals")
    save(viz.plot_cumulative_returns_grid(full_results), "10_cumulative_returns")
    save(viz.plot_equity_curves(primary_results, config["splits"], f"Portfolio equity: {PAIR_LABEL[primary]}", capital),
         "11_equity_curves")
    save(viz.plot_drawdowns(primary_results, f"Drawdowns: {PAIR_LABEL[primary]}"), "12_drawdowns")
    save(viz.plot_annual_returns(yearly, f"Annual net returns: {PAIR_LABEL[primary]}"), "13_annual_returns")

    etf_table = None
    if "etf" in datasets and primary[1] in datasets["etf"]:
        etf_prices = datasets["etf"]
        etf_frame = build_strategy_frame(traffic, etf_prices, *primary, params, config)
        etf_start = max(evaluation_start, warmup_end(etf_frame))
        etf_results = run_strategy_set(etf_frame, start=etf_start, **kwargs)
        etf_table = performance_table(etf_results, capital, kwargs["cash_rate_annual"], periods)
        write_table(etf_table, "performance_primary_etf", tables_dir)
        save(viz.plot_equity_curves(etf_results, config["splits"],
                                    f"Portfolio equity on an investable proxy ({config['data']['etf']['tickers'][primary[1]]} ETF)",
                                    capital), "11b_equity_curves_etf")

    # 7. Robustness --------------------------------------------------------------------------------------
    print("[6/9] robustness: splits and cross-market")
    split_table = rob.split_performance(frames[primary], windows, config)
    write_table(split_table, "performance_primary_by_split", tables_dir, index=False)
    cross_market = rob.cross_market_table(frames, windows, config)
    write_table(cross_market, "performance_cross_market_by_split", tables_dir, index=False)
    full_cross = []
    for pair, results in full_results.items():
        t = performance_table(results, capital, kwargs["cash_rate_annual"], periods)
        t.insert(0, "pair", PAIR_LABEL[pair])
        full_cross.append(t.rename_axis("strategy").reset_index())
    full_cross = pd.concat(full_cross, ignore_index=True)
    write_table(full_cross, "performance_cross_market_full_period", tables_dir, index=False)

    print("[7/9] robustness: parameter grid and sensitivities")
    robust = config["robustness"]
    selection_windows = {k: v for k, v in windows.items() if k != "holdout"}  # never tune on the holdout
    grids = {}
    for key in STRATEGY_NAMES:
        if key == "B":
            continue  # B does not depend on the volatility or Z-score window
        grid = rob.parameter_grid(datasets, *primary, config, robust["vol_windows"], robust["zscore_windows"],
                                  selection_windows, strategy=key)
        for split, table in grid.items():
            write_table(table, f"param_grid_{key}_{split}", tables_dir)
            grids[f"Strategy {key}, {split}"] = table
    save(viz.plot_parameter_heatmaps({k: v for k, v in grids.items() if k.startswith("Strategy A")},
                                     f"Strategy A Sharpe ratio by window choice ({PAIR_LABEL[primary]})"),
         "14_parameter_sensitivity")
    save(viz.plot_parameter_heatmaps({k: v for k, v in grids.items() if k.startswith("Strategy C")},
                                     f"Strategy C Sharpe ratio by window choice ({PAIR_LABEL[primary]})"),
         "14b_parameter_sensitivity_C")
    momentum_rows = {}
    for short, long in [(3, 14), (5, 20), (7, 30), (14, 60), (30, 90)]:
        frame = build_strategy_frame(traffic, prices, *primary, StrategyParams.from_config(config, ma_short=short, ma_long=long), config)
        start = max(evaluation_start, warmup_end(frame))
        momentum_rows[f"{short}/{long}"] = {
            split: rob.performance_summary(rob.run_backtest(frame["signal_B"], frame["return"], start=max(s, start), end=e, **kwargs),
                                           capital, kwargs["cash_rate_annual"], periods)["sharpe"]
            for split, (s, e) in selection_windows.items()}
    momentum_grid = pd.DataFrame(momentum_rows).T.rename_axis("ma_short/ma_long")
    write_table(momentum_grid, "param_grid_B_ma_windows", tables_dir)

    full_end = last_date
    costs = rob.cost_sensitivity(frames[primary], robust["cost_bps"], evaluation_start, full_end, config)
    delays = rob.delay_sensitivity(frames[primary], robust["execution_delays"], evaluation_start, full_end, config)
    availability = rob.availability_sensitivity(datasets, *primary, params, config, robust["availability_lags"],
                                                evaluation_start, full_end)
    write_table(costs, "sensitivity_costs", tables_dir)
    write_table(delays, "sensitivity_execution_delay", tables_dir)
    write_table(availability, "sensitivity_data_availability", tables_dir)
    save(viz.plot_sensitivity_lines({"Transaction cost (bp per unit turnover)": costs,
                                     "Execution delay (trading days)": delays,
                                     "Maritime data availability": availability},
                                    f"Sharpe ratio sensitivity, full period ({PAIR_LABEL[primary]})"),
         "15_cost_delay_sensitivity")

    long_short_frame = build_strategy_frame(traffic, prices, *primary, StrategyParams.from_config(config, mode="long_short"), config)
    long_short_table = rob.split_performance(long_short_frame, windows, config)
    write_table(long_short_table, "performance_primary_long_short_by_split", tables_dir, index=False)

    regime_table = None
    if "gpr" in datasets:
        regime_table = rob.regime_performance(frames[primary], regime, evaluation_start, full_end, config)
        write_table(regime_table, "gpr_regime_performance_primary", tables_dir, index=False)

    # 8-9. Summary ------------------------------------------------------------------------------------------
    print("[8/9] writing research summary")
    summary = build_summary(config, datasets, quality, evaluation_start, windows, primary, primary_table, split_table,
                            cross_market, correlation_table, costs, delays, availability, grids, momentum_grid,
                            long_short_table, regime_table, gpr_tables, etf_table)
    (ROOT / out["summary_path"]).write_text(summary, encoding="utf-8")
    print(f"[9/9] done - figures in {figures_dir}, tables in {tables_dir}")


def build_summary(config, datasets, quality, evaluation_start, windows, primary, primary_table, split_table,
                  cross_market, correlation_table, costs, delays, availability, grids, momentum_grid,
                  long_short_table, regime_table, gpr_tables, etf_table) -> str:
    """Generated markdown: only numbers computed in this run, with minimal templated wording."""
    lines = [f"# Research summary (generated {date.today().isoformat()})", "",
             "All numbers below are produced by `python run_research.py` from the cached raw data. "
             "Spot-price backtests are theoretical (FRED spot assessments are not directly tradable).", ""]
    traffic = datasets["traffic"]
    # Key results: every sentence is filled from computed numbers.
    bh_sharpe = primary_table.loc["Buy & hold", "sharpe"]
    strategy_sharpes = ", ".join(f"{k} {primary_table.loc[k, 'sharpe']:.2f}" for k in ("A", "B", "C"))
    beats_total = sum(
        group[(group["split"] == split) & (group["strategy"] == key)]["sharpe"].iloc[0]
        > group[(group["split"] == split) & (group["strategy"] == "Buy & hold")]["sharpe"].iloc[0]
        for _, group in cross_market.groupby(["region", "benchmark"]) for split in windows for key in ("A", "B", "C"))
    dev_grid, val_grid = grids.get("Strategy A, development"), grids.get("Strategy A, validation")
    flow = correlation_table[(correlation_table["relation"] == "flow change vs return")
                             & (correlation_table["sample"] == "full")]
    key = [f"- Primary pair {PAIR_LABEL[primary]}, full period: Sharpe {strategy_sharpes} vs buy-and-hold "
           f"{bh_sharpe:.2f} (SE about {primary_table.loc['Buy & hold', 'sharpe_se']:.2f}).",
           f"- Strategy Sharpe above buy-and-hold in {beats_total} of {3 * len(windows) * 4} pair x split x strategy cells.",
           f"- Same-day correlation of tanker flow changes and oil returns ranges from {flow['pearson'].min():.3f} "
           f"to {flow['pearson'].max():.3f} across the four pairs."]
    if dev_grid is not None and val_grid is not None:
        best = dev_grid.stack().idxmax()
        key.append(f"- Best development cell for Strategy A (vol {best[0]}, Z {best[1]}): Sharpe "
                   f"{dev_grid.loc[best]:.2f} in development, {val_grid.loc[best]:.2f} in validation.")
    key.append(f"- Strategy B Sharpe with weekly-release data {availability.loc['weekly release', 'B']:.2f} vs "
               f"{availability.iloc[1]['B']:.2f} with an optimistic {availability.index[1]}.")
    lines += ["## Key results", ""] + key + [""]
    lines += ["## Data", "", quality.to_markdown(index=False), "",
              f"Evaluation start after warm-up: **{evaluation_start.date()}**; splits: " +
              ", ".join(f"{k} {s.date()} to {e.date()}" for k, (s, e) in windows.items()) + ".", ""]

    lines += [f"## Headline backtest - {PAIR_LABEL[primary]} (full period, 5 bp, weekly-release availability)", "",
              headline_table(primary_table).to_markdown(), ""]

    view = split_table.pivot(index="strategy", columns="split", values="sharpe")[list(windows)]
    cagr = split_table.pivot(index="strategy", columns="split", values="cagr")[list(windows)]
    lines += ["## Chronological splits (primary pair)", "", "Sharpe ratio:", "", view.map(fmt_num).to_markdown(), "",
              "CAGR:", "", cagr.map(fmt_pct).to_markdown(), ""]

    sharpe_cross = cross_market.pivot_table(index=["region", "benchmark", "strategy"], columns="split",
                                            values="sharpe", sort=False)[list(windows)]
    lines += ["## All chokepoint / benchmark combinations (Sharpe by split)", "",
              sharpe_cross.map(fmt_num).to_markdown(), ""]

    beats = []
    for _, group in cross_market.groupby(["region", "benchmark"], sort=False):
        for split in windows:
            sub = group[group["split"] == split].set_index("strategy")
            bh = sub.loc["Buy & hold", "sharpe"]
            for key in ("A", "B", "C"):
                beats.append(sub.loc[key, "sharpe"] > bh)
    lines += [f"Strategy Sharpe above buy-and-hold Sharpe in **{sum(beats)} of {len(beats)}** "
              "strategy x pair x split cells.", ""]

    corr_view = correlation_table[["pair", "sample", "relation", "n", "n_eff", "pearson", "pearson_p", "pearson_p_adj",
                                   "spearman", "max_abs_ccf_lag", "max_abs_ccf", "ccf_band",
                                   "lags_outside_band_positive"]].copy()
    lines += ["## Correlation and lead-lag", "",
              "Lag convention: corr(tanker_t, oil_{t+k}); k > 0 means tanker data lead. "
              "`lags_outside_band_positive` counts lags k = 1..30 whose |correlation| exceeds the i.i.d. 95 % band "
              "(about 1.5 of 30 expected by chance; more for autocorrelated series). `n_eff` is Bartlett's "
              "autocorrelation-adjusted sample size and `pearson_p_adj` the p-value using it.", "",
              corr_view.to_markdown(index=False, floatfmt=".3f"), ""]
    if gpr_tables:
        lines += ["## Geopolitical-risk regimes (Caldara-Iacoviello GPR, point-in-time threshold)", "",
                  pd.concat(gpr_tables)[["pair", "sample", "relation", "regime", "n", "n_eff", "pearson", "pearson_p",
                                         "pearson_p_adj"]]
                  .to_markdown(index=False, floatfmt=".3f"), ""]
        if regime_table is not None:
            lines += [regime_table.to_markdown(index=False, floatfmt=".3f"), ""]

    lines += ["## Parameter sensitivity (development and validation only - holdout never used for selection)", ""]
    for label, grid in grids.items():
        lines += [f"{label} - Sharpe:", "", grid.map(fmt_num).to_markdown(), ""]
    lines += ["Strategy B moving-average windows - Sharpe:", "", momentum_grid.map(fmt_num).to_markdown(), ""]
    lines += ["## Cost, delay and data-availability sensitivity (full period, Sharpe)", "",
              costs.map(fmt_num).to_markdown(), "", delays.map(fmt_num).to_markdown(), "",
              availability.map(fmt_num).to_markdown(), ""]
    ls_view = long_short_table.pivot(index="strategy", columns="split", values="sharpe")[list(windows)]
    lines += ["## Long/short research extension (Sharpe by split)", "", ls_view.map(fmt_num).to_markdown(), ""]
    if etf_table is not None:
        lines += ["## Investable proxy (ETF) backtest", "", headline_table(etf_table).to_markdown(), ""]
    else:
        lines += ["## Investable proxy (ETF) backtest", "", "Not run: ETF price data unavailable in this run.", ""]

    hormuz = traffic[f"hormuz_{config['traffic']['measure']}"]
    before = hormuz.loc["2026-01-01":"2026-02-27"].mean()
    after = hormuz.loc["2026-03-01":].mean()
    if np.isfinite(before) and np.isfinite(after):
        lines += ["## Data note: Hormuz 2026", "",
                  f"Mean daily tanker transits through Hormuz: {before:.1f} (1 Jan - 27 Feb 2026) vs "
                  f"{after:.1f} (from 1 Mar 2026).", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
