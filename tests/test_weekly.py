import numpy as np
import pandas as pd
import pytest

from src.weekly import build_weekly_panel, log_change, robust_scale, weekly_close, weekly_traffic


def test_weekly_traffic_sums_saturday_to_friday_and_drops_partial_weeks():
    days = pd.date_range("2024-01-03", "2024-01-19", freq="D")  # Wed .. Fri
    daily = pd.Series(1.0, index=days)
    weekly = weekly_traffic(daily)
    # Week ending Fri 5 Jan has only Wed-Fri (3 days) -> dropped; next two weeks are complete.
    assert list(weekly.index.strftime("%Y-%m-%d")) == ["2024-01-12", "2024-01-19"]
    assert weekly["transits"].tolist() == [7.0, 7.0]


def test_weekly_close_uses_last_trading_day_when_friday_is_a_holiday():
    prices = pd.Series([10.0, 11.0, 12.0], index=pd.to_datetime(["2024-03-25", "2024-03-28", "2024-04-05"]))
    weekly = weekly_close(prices)  # Good Friday 29 Mar 2024 missing -> Thursday close
    assert weekly.loc["2024-03-29", "close"] == 11.0
    assert weekly.loc["2024-03-29", "close_date"] == pd.Timestamp("2024-03-28")
    assert weekly.loc["2024-03-29", "trading_days"] == 2


def test_log_change_values_and_non_positive_guard():
    series = pd.Series([100.0, 110.0, 0.0, 50.0])
    result = log_change(series)
    assert result.iloc[1] == pytest.approx(np.log(1.1))
    assert np.isnan(result.iloc[2]) and np.isnan(result.iloc[3])


def test_log_changes_sum_to_total_log_change():
    series = pd.Series([50.0, 80.0, 20.0, 65.0])
    assert log_change(series).sum() == pytest.approx(np.log(65 / 50))


def test_panel_aligns_weeks_and_flags_low_counts():
    days = pd.date_range("2024-01-06", periods=21, freq="D")  # three full Sat-Fri weeks
    daily = pd.Series([10.0] * 7 + [20.0] * 7 + [5.0] * 7, index=days)
    trading = days[days.dayofweek < 5]
    prices = pd.Series(np.repeat([80.0, 88.0, 66.0], 5), index=trading)
    panel = build_weekly_panel(daily, prices, low_count_threshold=50)
    assert panel["transits"].tolist() == [70.0, 140.0, 35.0]
    assert panel["dlog_tanker"].iloc[1] == pytest.approx(np.log(2))
    assert panel["dlog_oil"].iloc[2] == pytest.approx(np.log(66 / 88))
    assert panel["low_count"].tolist() == [False, False, True]
    assert panel["cum_log_tanker"].iloc[-1] == pytest.approx(np.log(35 / 70))


def test_robust_scale_ignores_single_outlier():
    rng = np.random.default_rng(0)
    values = pd.Series(rng.normal(0, 1, 2000))
    with_outlier = pd.concat([values, pd.Series([500.0])], ignore_index=True)
    assert robust_scale(values) == pytest.approx(1.0, rel=0.1)
    assert robust_scale(with_outlier) == pytest.approx(robust_scale(values), rel=0.01)
    assert with_outlier.std() > 5
