"""Signal construction for the three rule-based strategies.

All functions return the *desired* position decided at the close of each trading day, using only
information available at that close. The backtest shifts these signals before applying returns.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .indicators import compute_maritime_indicators, compute_oil_indicators
from .preprocessing import availability_from_config, sample_at_information_dates, simple_returns

STRATEGY_NAMES = {
    "A": "A: Volatility crossover",
    "B": "B: Tanker flow momentum",
    "C": "C: Combined signal",
}


@dataclass(frozen=True)
class StrategyParams:
    vol_window: int = 7
    zscore_window: int = 90
    ma_short: int = 7
    ma_long: int = 30
    mode: str = "long_cash"

    @classmethod
    def from_config(cls, config: dict, **overrides) -> "StrategyParams":
        values = {**config["strategy"], **overrides}
        return cls(**{key: values[key] for key in cls.__dataclass_fields__})


def position_from_condition(condition: pd.Series, mode: str = "long_cash") -> pd.Series:
    """Turn a boolean entry condition into a position via explicit entry/exit events.

    Entry: the condition switches from a valid False to True (a crossing).
    Exit: the condition switches from True to False.
    Days with an undefined condition (NaN) neither open nor close a position. Before the first
    entry the position is flat, so a condition that is already True after warm-up does not count.
    ``long_short`` holds -1 instead of 0 once the first valid observation exists.
    """
    state = condition.astype("float").where(condition.notna())
    previous = state.shift(1)
    events = pd.Series(float("nan"), index=condition.index)
    events[(state == 1) & (previous == 0)] = 1.0
    events[(state == 0) & (previous == 1)] = 0.0
    long_position = events.ffill().fillna(0.0)
    if mode == "long_cash":
        return long_position
    if mode == "long_short":
        started = state.notna().cummax()
        return (2 * long_position - 1).where(started, 0.0)
    raise ValueError(f"Unknown mode '{mode}' (use 'long_cash' or 'long_short')")


def _boolean(series_a: pd.Series, series_b: pd.Series, comparison) -> pd.Series:
    valid = series_a.notna() & series_b.notna()
    return comparison(series_a, series_b).astype("boolean").where(valid)


def volatility_condition(tanker_vol_z: pd.Series, oil_vol_z: pd.Series) -> pd.Series:
    """Strategy A condition: standardized tanker volatility above standardized oil volatility."""
    return _boolean(tanker_vol_z, oil_vol_z, lambda a, b: a > b)


def momentum_condition(ma_short: pd.Series, ma_long: pd.Series) -> pd.Series:
    """Strategy B condition: short-term tanker traffic below its long-term average."""
    return _boolean(ma_short, ma_long, lambda a, b: a < b)


def combined_condition(vol_cond: pd.Series, mom_cond: pd.Series) -> pd.Series:
    """Strategy C condition: both A and B conditions hold (undefined if either is undefined)."""
    valid = vol_cond.notna() & mom_cond.notna()
    return (vol_cond.fillna(False) & mom_cond.fillna(False)).astype("boolean").where(valid)


def build_strategy_frame(traffic: pd.DataFrame, prices: pd.DataFrame, region: str, benchmark: str,
                         params: StrategyParams, config: dict, availability: str | None = None,
                         availability_lag_days: int | None = None) -> pd.DataFrame:
    """Signals and inputs for one chokepoint/benchmark pair on that benchmark's trading days.

    Maritime features are computed on the calendar grid, then sampled at the latest information
    date per trading day (publication lag). Oil features use the benchmark's own trading days.
    """
    traffic_cfg, backtest_cfg = config["traffic"], config["backtest"]
    price = prices[benchmark].dropna()
    returns = simple_returns(price)
    oil = compute_oil_indicators(price, returns, params.vol_window, params.zscore_window)

    maritime = compute_maritime_indicators(
        traffic[f"{region}_{traffic_cfg['measure']}"], params.vol_window, params.zscore_window,
        sorted({params.ma_short, params.ma_long}), traffic_cfg["change"],
    )
    info_dates = availability_from_config(price.index, backtest_cfg, availability, availability_lag_days)
    sampled = sample_at_information_dates(maritime, price.index, info_dates)

    frame = pd.DataFrame({
        "price": oil["price"],
        "return": oil["return"],
        "oil_vol": oil["volatility"],
        "oil_vol_z": oil["vol_z"],
        "info_date": info_dates,
        "traffic": sampled["traffic"],
        "tanker_vol": sampled["volatility"],
        "tanker_vol_z": sampled["vol_z"],
        "ma_short": sampled[f"ma_{params.ma_short}"],
        "ma_long": sampled[f"ma_{params.ma_long}"],
    })
    frame["cond_A"] = volatility_condition(frame["tanker_vol_z"], frame["oil_vol_z"])
    frame["cond_B"] = momentum_condition(frame["ma_short"], frame["ma_long"])
    frame["cond_C"] = combined_condition(frame["cond_A"], frame["cond_B"])
    for key in STRATEGY_NAMES:
        frame[f"signal_{key}"] = position_from_condition(frame[f"cond_{key}"], params.mode)
    return frame


def warmup_end(frame: pd.DataFrame) -> pd.Timestamp:
    """First date on which every strategy's condition is defined (common evaluation start)."""
    defined = frame[[f"cond_{key}" for key in STRATEGY_NAMES]].notna().all(axis=1)
    if not defined.any():
        raise ValueError("No date with all strategy conditions defined - windows too long for the data?")
    return defined.idxmax()
