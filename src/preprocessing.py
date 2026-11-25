"""Clean raw data and align the two clocks of this project.

* Maritime data live on a **calendar-day** grid (ships transit on weekends; dates are UTC).
* Oil prices live on a **trading-day** grid (FRED leaves exchange holidays blank; Brent and WTI
  holidays differ because Brent is assessed in London and WTI in Cushing/New York).

Maritime indicators are computed on the calendar grid and then sampled on trading days at the
latest *information date* that would actually have been available (publication lag), so no signal
can use data that had not yet been released.
"""

from __future__ import annotations

import pandas as pd


def clean_portwatch(raw: pd.DataFrame, chokepoints: dict[str, str]) -> pd.DataFrame:
    """Wide calendar-daily frame with columns like ``hormuz_n_tanker``; missing days stay NaN."""
    frame = raw.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    columns = {}
    for key, portname in chokepoints.items():
        subset = frame.loc[frame["portname"] == portname].set_index("date").sort_index()
        if subset.empty:
            raise ValueError(f"Chokepoint '{portname}' not found in PortWatch data")
        if subset.index.duplicated().any():
            raise ValueError(f"Duplicate dates for '{portname}' in PortWatch data")
        for field in ("n_tanker", "capacity_tanker", "n_total"):
            columns[f"{key}_{field}"] = subset[field].astype(float)
    wide = pd.DataFrame(columns)
    full_calendar = pd.date_range(wide.index.min(), wide.index.max(), freq="D", name="date")
    return wide.reindex(full_calendar)


def clean_price_series(raw: pd.DataFrame, value_column: str | None = None) -> pd.Series:
    """Date-indexed price series with blanks (holidays) dropped. Non-positive prices are kept."""
    frame = raw.copy()
    value_column = value_column or [c for c in frame.columns if c != "date"][0]
    series = pd.to_numeric(frame[value_column], errors="coerce")
    series.index = pd.to_datetime(frame["date"])
    series.index.name = "date"
    return series.dropna().sort_index()


def simple_returns(prices: pd.Series) -> pd.Series:
    """Close-to-close simple returns, measured from the last strictly positive price.

    A percentage return is undefined when a price is zero or negative (WTI spot printed
    -36.98 USD/bbl on 20 April 2020). Such a day gets NaN, and the next positive price is compared
    with the last positive price before the event (8.91 / 18.27 - 1 = -51 % on 21 April 2020).
    The crash is therefore kept in the return series instead of being skipped, while no
    meaningless value such as -302 % is produced. Non-positive days are flagged as invalid.
    """
    positive = prices.where(prices > 0)
    last_positive = positive.ffill().shift(1)
    returns = positive / last_positive - 1.0
    return returns


def information_dates(trading_dates: pd.DatetimeIndex, mode: str, lag_days: int = 1,
                      release_weekday: int = 1, coverage_lag_days: int = 2) -> pd.DatetimeIndex:
    """Latest maritime observation date usable for a decision at the close of each trading date.

    ``daily_lag``: observation of day ``d`` usable from ``d + lag_days`` (optimistic, lag >= 1).
    ``weekly_release``: data are published once a week on ``release_weekday`` and cover up to
    ``coverage_lag_days`` before the release (Tuesday release -> data through Sunday).
    """
    dates = pd.DatetimeIndex(trading_dates)
    if mode == "daily_lag":
        if lag_days < 1:
            raise ValueError("lag_days must be >= 1: same-day UTC transit counts are not observable at the close")
        return dates - pd.to_timedelta(lag_days, unit="D")
    if mode == "weekly_release":
        days_since_release = (dates.dayofweek - release_weekday) % 7
        last_release = dates - pd.to_timedelta(days_since_release, unit="D")
        return last_release - pd.to_timedelta(coverage_lag_days, unit="D")
    raise ValueError(f"Unknown availability mode '{mode}' (use 'weekly_release' or 'daily_lag')")


def sample_at_information_dates(calendar_frame: pd.DataFrame | pd.Series, trading_dates: pd.DatetimeIndex,
                                info_dates: pd.DatetimeIndex) -> pd.DataFrame | pd.Series:
    """For each trading date take the calendar-grid value at its information date (as-of lookup)."""
    sampled = calendar_frame.reindex(pd.DatetimeIndex(info_dates), method="ffill")
    sampled.index = pd.DatetimeIndex(trading_dates, name="date")
    return sampled


def availability_from_config(trading_dates: pd.DatetimeIndex, backtest_cfg: dict,
                             mode: str | None = None, lag_days: int | None = None) -> pd.DatetimeIndex:
    return information_dates(
        trading_dates,
        mode or backtest_cfg["availability"],
        lag_days if lag_days is not None else backtest_cfg["availability_lag_days"],
        backtest_cfg["release_weekday"],
        backtest_cfg["release_coverage_lag_days"],
    )


def build_datasets(raw: dict[str, pd.DataFrame], config: dict) -> dict[str, pd.DataFrame]:
    """Return the cleaned calendar-day maritime frame and the trading-day price frame.

    ``prices`` has one row per date on which *either* benchmark traded; each column is NaN on its own
    holidays. Strategies for one benchmark use only the dates on which that benchmark has a price.
    """
    data_cfg = config["data"]
    start = pd.Timestamp(data_cfg["start_date"])
    end = pd.Timestamp(data_cfg["end_date"]) if data_cfg.get("end_date") else None

    traffic = clean_portwatch(raw["portwatch"], data_cfg["chokepoints"]).loc[start:end]
    prices = pd.DataFrame({
        benchmark: clean_price_series(raw[f"fred_{benchmark}"]) for benchmark in data_cfg["fred_series"]
    }).loc[start:end]
    # Restrict prices to the window covered by maritime data so both clocks share one period.
    prices = prices.loc[: traffic.index.max() + pd.Timedelta(days=14)]

    datasets = {"traffic": traffic, "prices": prices}
    etf = {b: clean_price_series(raw[f"etf_{b}"], "adjclose") for b in data_cfg["fred_series"] if f"etf_{b}" in raw}
    if etf:
        datasets["etf"] = pd.DataFrame(etf).loc[start:prices.index.max()]
    if "gpr" in raw:
        gpr = raw["gpr"].set_index("date")["GPRD"].sort_index()
        datasets["gpr"] = gpr.loc[start:end].to_frame()
    return datasets


def data_quality_report(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per series: coverage, observation counts and anomalies worth documenting."""
    rows = []
    traffic = datasets["traffic"]
    for column in traffic.columns:
        series = traffic[column]
        rows.append({
            "series": column, "grid": "calendar day", "first": series.first_valid_index(),
            "last": series.last_valid_index(), "observations": int(series.notna().sum()),
            "missing": int(series.isna().sum()), "zero_values": int((series == 0).sum()),
            "non_positive": int((series <= 0).sum()),
        })
    for name in ("prices", "etf"):
        if name not in datasets:
            continue
        for column in datasets[name].columns:
            series = datasets[name][column].dropna()
            business_days = pd.bdate_range(series.index.min(), series.index.max())
            rows.append({
                "series": f"{name}_{column}", "grid": "trading day", "first": series.index.min(),
                "last": series.index.max(), "observations": len(series),
                "missing": len(business_days.difference(series.index)),  # weekday holidays
                "zero_values": int((series == 0).sum()), "non_positive": int((series <= 0).sum()),
            })
    report = pd.DataFrame(rows)
    report["first"] = pd.to_datetime(report["first"]).dt.date
    report["last"] = pd.to_datetime(report["last"]).dt.date
    return report
