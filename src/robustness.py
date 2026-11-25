"""Robustness checks: chronological splits, parameter grids, cost/delay/availability sensitivity,
cross-market comparison and a geopolitical-risk regime split. Shared by the pipeline and dashboard."""

from __future__ import annotations

import itertools

import pandas as pd

from .backtest import run_backtest, run_strategy_set
from .metrics import performance_summary, performance_table
from .strategies import StrategyParams, build_strategy_frame, warmup_end

STRATEGIES = ("A", "B", "C")


def split_windows(splits: dict, evaluation_start: pd.Timestamp, last_date: pd.Timestamp) -> dict:
    """Chronological windows, with the development window starting after the warm-up."""
    windows = {}
    for name, (start, end) in splits.items():
        start = max(pd.Timestamp(start), evaluation_start)
        end = pd.Timestamp(end) if end else last_date
        if start < end:
            windows[name] = (start, end)
    return windows


def backtest_kwargs(config: dict, **overrides) -> dict:
    cfg = config["backtest"]
    values = {
        "cost_bps": cfg["cost_bps"], "execution_delay": cfg["execution_delay"],
        "initial_capital": cfg["initial_capital"], "cash_rate_annual": cfg["cash_rate_annual"],
        "periods_per_year": cfg["trading_days_per_year"],
    }
    values.update(overrides)
    return values


def split_performance(frame: pd.DataFrame, windows: dict, config: dict, **overrides) -> pd.DataFrame:
    """Performance table per split; each split starts from fresh capital."""
    kwargs = backtest_kwargs(config, **overrides)
    tables = []
    for name, (start, end) in windows.items():
        results = run_strategy_set(frame, start=start, end=end, **kwargs)
        table = performance_table(results, kwargs["initial_capital"], kwargs["cash_rate_annual"],
                                  kwargs["periods_per_year"])
        table.insert(0, "split", name)
        tables.append(table)
    return pd.concat(tables).rename_axis("strategy").reset_index()


def parameter_grid(datasets: dict, region: str, benchmark: str, config: dict, vol_windows: list[int],
                   zscore_windows: list[int], windows: dict, strategy: str = "A",
                   metric: str = "sharpe", prices: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    """Metric for every (vol window, Z-score window) pair and split.

    All grid cells share one evaluation start (after the *longest* warm-up), so they are comparable.
    """
    prices = datasets["prices"] if prices is None else prices
    frames = {}
    for vol_window, z_window in itertools.product(vol_windows, zscore_windows):
        params = StrategyParams.from_config(config, vol_window=vol_window, zscore_window=z_window)
        frames[(vol_window, z_window)] = build_strategy_frame(datasets["traffic"], prices, region, benchmark,
                                                              params, config)
    common_start = max(warmup_end(frame) for frame in frames.values())
    kwargs = backtest_kwargs(config)
    grids = {}
    for split, (start, end) in windows.items():
        start = max(start, common_start)
        grid = pd.DataFrame(index=pd.Index(vol_windows, name="vol_window"),
                            columns=pd.Index(zscore_windows, name="zscore_window"), dtype=float)
        for (vol_window, z_window), frame in frames.items():
            result = run_backtest(frame[f"signal_{strategy}"], frame["return"], start=start, end=end, **kwargs)
            grid.loc[vol_window, z_window] = performance_summary(
                result, kwargs["initial_capital"], kwargs["cash_rate_annual"], kwargs["periods_per_year"])[metric]
        grids[split] = grid
    return grids


def _metric_by(frame: pd.DataFrame, start, end, config: dict, metric: str, **overrides) -> dict:
    kwargs = backtest_kwargs(config, **overrides)
    out = {}
    for key in STRATEGIES:
        result = run_backtest(frame[f"signal_{key}"], frame["return"], start=start, end=end, **kwargs)
        out[key] = performance_summary(result, kwargs["initial_capital"], kwargs["cash_rate_annual"],
                                       kwargs["periods_per_year"])[metric]
    return out


def cost_sensitivity(frame: pd.DataFrame, costs: list[float], start, end, config: dict,
                     metric: str = "sharpe") -> pd.DataFrame:
    table = pd.DataFrame({cost: _metric_by(frame, start, end, config, metric, cost_bps=cost) for cost in costs}).T
    table.index.name = "cost_bps"
    return table


def delay_sensitivity(frame: pd.DataFrame, delays: list[int], start, end, config: dict,
                      metric: str = "sharpe") -> pd.DataFrame:
    table = pd.DataFrame({d: _metric_by(frame, start, end, config, metric, execution_delay=d) for d in delays}).T
    table.index.name = "execution_delay"
    return table


def availability_sensitivity(datasets: dict, region: str, benchmark: str, params: StrategyParams, config: dict,
                             lags: list[int], start, end, metric: str = "sharpe",
                             prices: pd.DataFrame | None = None) -> pd.DataFrame:
    """Weekly-release assumption versus optimistic fixed daily publication lags."""
    prices = datasets["prices"] if prices is None else prices
    rows = {}
    variants = [("weekly release", "weekly_release", None)] + [(f"{lag}d lag", "daily_lag", lag) for lag in lags]
    for label, mode, lag in variants:
        frame = build_strategy_frame(datasets["traffic"], prices, region, benchmark, params, config,
                                     availability=mode, availability_lag_days=lag)
        rows[label] = _metric_by(frame, start, end, config, metric)
    table = pd.DataFrame(rows).T
    table.index.name = "data_availability"
    return table


def cross_market_table(frames: dict[tuple[str, str], pd.DataFrame], windows: dict, config: dict) -> pd.DataFrame:
    """Sharpe, CAGR and max drawdown for every chokepoint x benchmark x split x strategy (incl. buy & hold)."""
    rows = []
    for (region, benchmark), frame in frames.items():
        table = split_performance(frame, windows, config)
        table.insert(0, "benchmark", benchmark)
        table.insert(0, "region", region)
        rows.append(table)
    return pd.concat(rows, ignore_index=True)


def gpr_regime(gpr: pd.Series, smoothing: int, quantile: float, window: int) -> pd.Series:
    """True when the trailing-mean GPR index exceeds its own trailing quantile (point-in-time)."""
    daily = gpr.asfreq("D").ffill()
    smoothed = daily.rolling(smoothing, min_periods=smoothing).mean()
    threshold = smoothed.rolling(window, min_periods=window // 2).quantile(quantile)
    regime = (smoothed > threshold).astype("boolean").where(threshold.notna())
    return regime


def regime_performance(frame: pd.DataFrame, regime: pd.Series, start, end, config: dict) -> pd.DataFrame:
    """Annualized mean and Sharpe of each strategy's daily net returns inside and outside the regime.

    The full backtest is run once; days are then grouped by the regime prevailing on that day
    (lagged by one day so the label itself is known before the return is earned).
    """
    kwargs = backtest_kwargs(config)
    periods = kwargs["periods_per_year"]
    label = regime.shift(1).reindex(frame.index, method="ffill").loc[start:end]
    results = run_strategy_set(frame, start=start, end=end, **kwargs)
    rows = []
    for name, result in results.items():
        if name == "Cash":
            continue
        for regime_name, mask in (("high geopolitical risk", label == True),  # noqa: E712
                                  ("normal", label == False)):  # noqa: E712
            returns = result["net_return"][mask.fillna(False).to_numpy()]
            std = returns.std(ddof=1)
            rows.append({
                "strategy": name, "regime": regime_name, "days": len(returns),
                "annualized_mean": returns.mean() * periods,
                "sharpe": returns.mean() / std * periods ** 0.5 if std > 0 else float("nan"),
            })
    return pd.DataFrame(rows)
