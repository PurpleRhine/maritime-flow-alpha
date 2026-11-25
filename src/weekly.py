"""Weekly data foundation: tanker transits and oil prices on one comparable weekly grid.

Week definition: Saturday to Friday (pandas ``W-FRI``), labelled by the Friday.

* Tanker traffic: sum of the 7 daily transit counts (UTC) of that week. Weeks with fewer than
  7 daily observations (first/last week of the sample) are dropped.
* Oil price: close of the last trading day of the week (normally Friday). The weekly return
  therefore spans Friday close to Friday close, i.e. the same Saturday-Friday interval as the
  tanker sum, so both weekly changes describe the same 7 days.

Weekly log change: ``dlog_t = log(x_t) - log(x_{t-1})``. Log changes add up over time, are
symmetric (+0.1 and -0.1 cancel), and are unit-free, so tanker counts and USD prices become
directly comparable on one axis. A log change of 0.10 is about +10.5 %, -0.10 about -9.5 %.
Non-positive values have no logarithm and give NaN (not an issue for weekly data here).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

WEEK = "W-FRI"


def weekly_traffic(daily: pd.Series, min_days: int = 7) -> pd.DataFrame:
    """Weekly transit sum plus the number of daily observations behind it."""
    grouped = daily.resample(WEEK)
    frame = pd.DataFrame({"transits": grouped.sum(min_count=1), "days": grouped.count()})
    return frame[frame["days"] >= min_days]


def weekly_close(prices: pd.Series) -> pd.DataFrame:
    """Last available close of each week, its date, and the number of trading days in the week."""
    prices = prices.dropna()
    grouped = prices.resample(WEEK)
    frame = pd.DataFrame({
        "close": grouped.last(),
        "close_date": prices.index.to_series().resample(WEEK).last(),
        "trading_days": grouped.count(),
    })
    return frame[frame["trading_days"] > 0]


def log_change(series: pd.Series) -> pd.Series:
    """log(x_t / x_{t-1}); NaN where either value is not strictly positive."""
    positive = series.where(series > 0)
    return np.log(positive).diff()


def standardize(series: pd.Series) -> pd.Series:
    """Divide by the full-sample standard deviation (descriptive scaling for charts, not a signal)."""
    return series / series.std(ddof=1)


def robust_scale(series: pd.Series) -> float:
    """Robust standard deviation: 1.4826 x median absolute deviation (equals the std for normal data).

    Unlike the ordinary standard deviation it is barely moved by a few extreme weeks, so the
    2026 Hormuz collapse does not shrink every other week to a flat line.
    """
    values = series.dropna()
    return float(1.4826 * (values - values.median()).abs().median())


def robust_standardize(series: pd.Series) -> pd.Series:
    """Series divided by its robust standard deviation (descriptive scaling for charts, not a signal)."""
    scale = robust_scale(series)
    return series / scale if scale > 0 else series * np.nan


def build_weekly_panel(daily_traffic: pd.Series, prices: pd.Series, low_count_threshold: int = 50) -> pd.DataFrame:
    """One row per complete week with levels, log changes and data-quality flags.

    ``low_count`` marks weeks with fewer than ``low_count_threshold`` transits: there, a change of a few
    ships moves the log change by a lot, so those values are mostly counting noise.
    """
    traffic = weekly_traffic(daily_traffic)
    oil = weekly_close(prices)
    panel = traffic.join(oil, how="inner")
    panel["dlog_tanker"] = log_change(panel["transits"])
    panel["dlog_oil"] = log_change(panel["close"])
    # A change is only valid if the previous row is the directly preceding week.
    gap = panel.index.to_series().diff() != pd.Timedelta(weeks=1)
    panel.loc[gap, ["dlog_tanker", "dlog_oil"]] = np.nan
    panel["low_count"] = panel["transits"] < low_count_threshold
    panel["cum_log_tanker"] = panel["dlog_tanker"].fillna(0).cumsum()
    panel["cum_log_oil"] = panel["dlog_oil"].fillna(0).cumsum()
    panel.index.name = "week_ending"
    return panel


def data_checks(panel: pd.DataFrame, daily_traffic: pd.Series, prices: pd.Series) -> dict:
    """Plain facts about the weekly data foundation, for review before any analysis."""
    daily_prices = prices.dropna()
    return {
        "weeks": len(panel),
        "first_week": panel.index.min().date(),
        "last_week": panel.index.max().date(),
        "daily_tanker_days_missing": int(daily_traffic.isna().sum()),
        "daily_tanker_zero_days": int((daily_traffic == 0).sum()),
        "weeks_low_count": int(panel["low_count"].sum()),
        "weeks_close_not_friday": int((panel["close_date"].dt.dayofweek != 4).sum()),
        "weeks_with_<4_trading_days": int((panel["trading_days"] < 4).sum()),
        "non_positive_daily_prices": int((daily_prices <= 0).sum()),
        "non_positive_weekly_closes": int((panel["close"] <= 0).sum()),
        "missing_weekly_changes": int(panel["dlog_tanker"].isna().sum() + panel["dlog_oil"].isna().sum()),
        "std_dlog_tanker": float(panel["dlog_tanker"].std()),
        "std_dlog_oil": float(panel["dlog_oil"].std()),
    }


def largest_moves(panel: pd.DataFrame, column: str, n: int = 10) -> pd.DataFrame:
    """The n weeks with the largest absolute log change, to check against known events."""
    order = panel[column].abs().sort_values(ascending=False).index[:n]
    view = panel.loc[order, ["transits", "close", "dlog_tanker", "dlog_oil", "low_count"]].copy()
    view.insert(0, "pct_change", np.expm1(panel.loc[order, column]))
    return view
