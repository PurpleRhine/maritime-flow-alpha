import numpy as np
import pandas as pd
import pytest

from src.indicators import crossings, rolling_volatility, rolling_zscore, traffic_change, trailing_mean
from src.preprocessing import information_dates, sample_at_information_dates, simple_returns


def series(values, start="2024-01-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="D"), dtype=float)


def test_rolling_volatility_matches_manual_sample_std():
    data = series([1.0, 2.0, 4.0, 7.0])
    vol = rolling_volatility(data, 3)
    assert vol.iloc[:2].isna().all()
    assert vol.iloc[2] == pytest.approx(np.std([1, 2, 4], ddof=1))
    assert vol.iloc[3] == pytest.approx(np.std([2, 4, 7], ddof=1))


def test_rolling_volatility_skips_missing_observations():
    data = series([1.0, np.nan, 2.0, 4.0])
    vol = rolling_volatility(data, 3)
    assert np.isnan(vol.iloc[1])
    assert vol.iloc[3] == pytest.approx(np.std([1, 2, 4], ddof=1))


def test_rolling_zscore_manual_value_and_trailing_only():
    data = series([1.0, 2.0, 3.0, 10.0])
    z = rolling_zscore(data, 3)
    window = np.array([2.0, 3.0, 10.0])
    assert z.iloc[3] == pytest.approx((10 - window.mean()) / window.std(ddof=1))
    # Changing a future value must not change earlier Z-scores (no look-ahead).
    changed = data.copy()
    changed.iloc[3] = -50
    assert rolling_zscore(changed, 3).iloc[2] == pytest.approx(z.iloc[2])


def test_rolling_zscore_zero_dispersion_is_nan():
    z = rolling_zscore(series([5.0, 5.0, 5.0, 5.0]), 3)
    assert z.isna().all()


def test_trailing_mean_is_not_centered():
    ma = trailing_mean(series([1.0, 2.0, 3.0, 4.0]), 2)
    assert np.isnan(ma.iloc[0])
    assert list(ma.iloc[1:]) == [1.5, 2.5, 3.5]


def test_traffic_change_log1p_handles_zero_counts():
    change = traffic_change(series([0.0, 1.0, 0.0]), "log1p")
    assert change.iloc[1] == pytest.approx(np.log(2))
    assert change.iloc[2] == pytest.approx(-np.log(2))


def test_crossings_detects_both_directions_and_ignores_first_valid_day():
    a = series([np.nan, 2.0, 0.0, 2.0, 2.0])
    b = series([1.0, 1.0, 1.0, 1.0, 3.0])
    assert list(crossings(a, b)) == [0, 0, -1, 1, -1]


def test_simple_returns_handle_negative_prices():
    prices = series([20.0, 10.0, -5.0, 8.0, 0.0, 16.0])
    returns = simple_returns(prices)
    assert returns.iloc[1] == pytest.approx(-0.5)
    assert np.isnan(returns.iloc[2])                 # negative price: undefined
    assert returns.iloc[3] == pytest.approx(8 / 10 - 1)  # bridged to last positive price
    assert np.isnan(returns.iloc[4])                 # zero price: undefined
    assert returns.iloc[5] == pytest.approx(16 / 8 - 1)


def test_weekly_release_information_dates():
    # Tue 2024-01-09 release covers data through Sun 2024-01-07.
    trading = pd.DatetimeIndex(["2024-01-08", "2024-01-09", "2024-01-12", "2024-01-16"])
    info = information_dates(trading, "weekly_release", release_weekday=1, coverage_lag_days=2)
    assert list(info.strftime("%Y-%m-%d")) == ["2023-12-31", "2024-01-07", "2024-01-07", "2024-01-14"]
    assert (info < trading).all()


def test_daily_lag_rejects_same_day_information():
    with pytest.raises(ValueError):
        information_dates(pd.DatetimeIndex(["2024-01-08"]), "daily_lag", lag_days=0)


def test_sampling_uses_only_information_date_values():
    calendar = series(range(10), start="2024-01-01")
    trading = pd.DatetimeIndex(["2024-01-05", "2024-01-08"])
    info = pd.DatetimeIndex(["2024-01-03", "2024-01-07"])
    sampled = sample_at_information_dates(calendar, trading, info)
    assert list(sampled) == [2.0, 6.0]
