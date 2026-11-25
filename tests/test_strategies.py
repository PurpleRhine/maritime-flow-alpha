import numpy as np
import pandas as pd
import pytest

from src.strategies import (StrategyParams, build_strategy_frame, combined_condition, momentum_condition,
                            position_from_condition, volatility_condition)


def idx(n, start="2024-01-01"):
    return pd.date_range(start, periods=n, freq="D")


def condition(values):
    return pd.Series(values, index=idx(len(values)), dtype="boolean")


def test_position_requires_crossing_to_enter():
    # Condition already True after warm-up: no entry until it turns False and then True again.
    cond = condition([None, True, True, False, True, True, False])
    assert list(position_from_condition(cond)) == [0, 0, 0, 0, 1, 1, 0]


def test_position_holds_through_undefined_condition():
    cond = condition([False, True, None, True, False])
    assert list(position_from_condition(cond)) == [0, 1, 1, 1, 0]


def test_long_short_mode():
    cond = condition([None, False, True, False])
    assert list(position_from_condition(cond, "long_short")) == [0, -1, 1, -1]


def test_volatility_condition_strict_and_nan_aware():
    a = pd.Series([1.0, 1.0, np.nan], index=idx(3))
    b = pd.Series([0.0, 1.0, 0.0], index=idx(3))
    result = volatility_condition(a, b)
    assert result.iloc[0] == True  # noqa: E712
    assert result.iloc[1] == False  # noqa: E712 - equal is not "above"
    assert pd.isna(result.iloc[2])


def test_momentum_and_combined_conditions():
    short = pd.Series([1.0, 3.0, 1.0], index=idx(3))
    long = pd.Series([2.0, 2.0, 2.0], index=idx(3))
    mom = momentum_condition(short, long)
    vol = condition([True, True, False])
    assert list(mom) == [True, False, True]
    assert list(combined_condition(vol, mom)) == [True, False, False]


def test_mode_validation():
    with pytest.raises(ValueError):
        position_from_condition(condition([True]), "leveraged")


def _toy_inputs(n_days=200, seed=0):
    rng = np.random.default_rng(seed)
    calendar = pd.date_range("2023-01-01", periods=n_days, freq="D")
    traffic = pd.DataFrame({"x_n_tanker": rng.poisson(30, n_days).astype(float)}, index=calendar)
    trading = calendar[calendar.dayofweek < 5]
    prices = pd.DataFrame({"brent": 70 * np.cumprod(1 + rng.normal(0, 0.02, len(trading)))}, index=trading)
    config = {
        "strategy": {"vol_window": 5, "zscore_window": 20, "ma_short": 3, "ma_long": 10, "mode": "long_cash"},
        "traffic": {"measure": "n_tanker", "change": "log1p"},
        "backtest": {"availability": "weekly_release", "availability_lag_days": 1, "release_weekday": 1,
                     "release_coverage_lag_days": 2},
    }
    return traffic, prices, config


def test_signals_do_not_use_unpublished_maritime_data():
    traffic, prices, config = _toy_inputs()
    params = StrategyParams.from_config(config)
    frame = build_strategy_frame(traffic, prices, "x", "brent", params, config)
    cutoff = pd.Timestamp("2023-05-03")  # Wednesday
    tampered = traffic.copy()
    tampered.loc[tampered.index > frame.loc[cutoff, "info_date"], "x_n_tanker"] = 999.0
    tampered_frame = build_strategy_frame(tampered, prices, "x", "brent", params, config)
    columns = ["tanker_vol_z", "ma_short", "ma_long", "signal_A", "signal_B", "signal_C"]
    pd.testing.assert_frame_equal(frame.loc[:cutoff, columns], tampered_frame.loc[:cutoff, columns])
    assert (frame["info_date"] < frame.index).all()


def test_signals_do_not_use_future_prices():
    traffic, prices, config = _toy_inputs()
    params = StrategyParams.from_config(config)
    frame = build_strategy_frame(traffic, prices, "x", "brent", params, config)
    cutoff = prices.index[100]
    tampered = prices.copy()
    tampered.loc[tampered.index > cutoff, "brent"] *= 3
    tampered_frame = build_strategy_frame(traffic, tampered, "x", "brent", params, config)
    pd.testing.assert_series_equal(frame.loc[:cutoff, "signal_A"], tampered_frame.loc[:cutoff, "signal_A"])
