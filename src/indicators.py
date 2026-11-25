"""Trailing indicators. Every window ends at (and includes) the current observation - never centred."""

from __future__ import annotations

import numpy as np
import pandas as pd


def traffic_change(traffic: pd.Series, method: str = "log1p") -> pd.Series:
    """Daily change in tanker traffic.

    ``log1p``: log(1 + x_t) - log(1 + x_{t-1}); defined for zero counts (Hormuz in 2026).
    ``diff``: x_t - x_{t-1} in transits per day.
    """
    if method == "log1p":
        return np.log1p(traffic).diff()
    if method == "diff":
        return traffic.diff()
    raise ValueError(f"Unknown traffic change method '{method}' (use 'log1p' or 'diff')")


def trailing_mean(series: pd.Series, window: int) -> pd.Series:
    """Trailing moving average; NaN until ``window`` observations are available."""
    return series.rolling(window, min_periods=window).mean()


def _on_valid_observations(series: pd.Series, func) -> pd.Series:
    """Apply a rolling function to the non-missing observations only, then restore the index.

    Windows therefore count *observations*: a missing return (e.g. the negative WTI print) is
    skipped instead of blanking every window that contains it.
    """
    valid = series.dropna()
    return func(valid).reindex(series.index)


def rolling_volatility(changes: pd.Series, window: int) -> pd.Series:
    """Trailing sample standard deviation (ddof=1) of ``window`` valid observations."""
    if window < 2:
        raise ValueError("Volatility window must be at least 2 observations")
    return _on_valid_observations(changes, lambda s: s.rolling(window, min_periods=window).std(ddof=1))


def rolling_zscore(series: pd.Series, window: int) -> pd.Series:
    """(x_t - mean) / std over the trailing ``window`` valid observations, including x_t.

    A window with zero dispersion has no defined Z-score and returns NaN.
    """
    if window < 2:
        raise ValueError("Z-score window must be at least 2 observations")

    def zscore(valid: pd.Series) -> pd.Series:
        rolling = valid.rolling(window, min_periods=window)
        std = rolling.std(ddof=1)
        return (valid - rolling.mean()) / std.where(std > 0)

    return _on_valid_observations(series, zscore)


def crossings(series_a: pd.Series, series_b: pd.Series) -> pd.Series:
    """+1 where ``a`` crosses above ``b``, -1 where it crosses below, 0 otherwise.

    A crossing requires valid values on both the current and the previous observation, so the
    first valid day after a warm-up is never counted as a crossing.
    """
    above = (series_a > series_b).astype(float)
    valid = series_a.notna() & series_b.notna()
    above = above.where(valid)
    previous = above.shift(1)
    result = pd.Series(0, index=series_a.index, dtype=int)
    result[(above == 1) & (previous == 0)] = 1
    result[(above == 0) & (previous == 1)] = -1
    return result


def compute_maritime_indicators(traffic: pd.Series, vol_window: int, zscore_window: int,
                                ma_windows: list[int], change_method: str = "log1p") -> pd.DataFrame:
    """Calendar-grid maritime features for one chokepoint."""
    changes = traffic_change(traffic, change_method)
    volatility = rolling_volatility(changes, vol_window)
    frame = pd.DataFrame({
        "traffic": traffic,
        "change": changes,
        "volatility": volatility,
        "vol_z": rolling_zscore(volatility, zscore_window),
    })
    for window in ma_windows:
        frame[f"ma_{window}"] = trailing_mean(traffic, window)
    return frame


def compute_oil_indicators(prices: pd.Series, returns: pd.Series, vol_window: int,
                           zscore_window: int) -> pd.DataFrame:
    """Trading-grid oil features for one benchmark."""
    volatility = rolling_volatility(returns, vol_window)
    return pd.DataFrame({
        "price": prices,
        "return": returns,
        "volatility": volatility,
        "vol_z": rolling_zscore(volatility, zscore_window),
    })
