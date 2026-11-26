import numpy as np
import pandas as pd
import pytest

from src.backtest import buy_and_hold, extract_trades, run_backtest


def idx(n):
    return pd.date_range("2024-01-01", periods=n, freq="B")


def test_position_is_shifted_by_execution_delay():
    signal = pd.Series([1.0, 0.0, 1.0, 1.0, 0.0], index=idx(5))
    returns = pd.Series([0.10, 0.20, -0.10, 0.05, 0.30], index=idx(5))
    result = run_backtest(signal, returns, cost_bps=0, execution_delay=1)
    assert list(result["position"]) == [0, 1, 0, 1, 1]
    assert list(result["gross_return"]) == pytest.approx([0, 0.20, 0, 0.05, 0.30])


def test_zero_delay_is_rejected():
    s = pd.Series([1.0, 1.0], index=idx(2))
    with pytest.raises(ValueError):
        run_backtest(s, s * 0, execution_delay=0)


def test_leverage_is_rejected():
    s = pd.Series([2.0, 2.0], index=idx(2))
    with pytest.raises(ValueError):
        run_backtest(s, s * 0)


def test_future_returns_do_not_change_past_results():
    signal = pd.Series([1.0, 1.0, 0.0, 1.0], index=idx(4))
    returns = pd.Series([0.01, 0.02, 0.03, 0.04], index=idx(4))
    base = run_backtest(signal, returns)
    changed = returns.copy()
    changed.iloc[-1] = -0.9
    pd.testing.assert_frame_equal(base.iloc[:3], run_backtest(signal, changed).iloc[:3])


def test_transaction_costs_from_turnover():
    signal = pd.Series([1.0, 1.0, 0.0, 0.0], index=idx(4))
    returns = pd.Series([0.0, 0.0, 0.0, 0.0], index=idx(4))
    result = run_backtest(signal, returns, cost_bps=10, execution_delay=1)
    # positions: 0, 1, 1, 0 -> turnover 0, 1, 0, 1 -> cost 10 bp twice
    assert list(result["turnover"]) == [0, 1, 0, 1]
    assert result["cost"].sum() == pytest.approx(0.002)
    assert result["equity"].iloc[-1] == pytest.approx(10_000 * 0.999 * 0.999)


def test_long_short_flip_costs_two_units():
    signal = pd.Series([1.0, -1.0, -1.0], index=idx(3))
    returns = pd.Series([0.0, 0.0, 0.0], index=idx(3))
    result = run_backtest(signal, returns, cost_bps=5, execution_delay=1)
    assert list(result["turnover"]) == [0, 1, 2]


def test_equity_curve_compounds_net_returns():
    signal = pd.Series([1.0, 1.0, 1.0], index=idx(3))
    returns = pd.Series([0.0, 0.10, -0.05], index=idx(3))
    result = run_backtest(signal, returns, cost_bps=0, initial_capital=1000, execution_delay=1)
    assert list(result["equity"]) == pytest.approx([1000, 1100, 1045])
    assert result["drawdown"].iloc[-1] == pytest.approx(1045 / 1100 - 1)


def test_cash_rate_accrues_only_when_flat():
    signal = pd.Series([0.0, 0.0, 0.0], index=idx(3))
    returns = pd.Series([0.5, 0.5, 0.5], index=idx(3))
    result = run_backtest(signal, returns, cost_bps=0, cash_rate_annual=0.0252, periods_per_year=252)
    assert result["net_return"].tolist() == pytest.approx([0.0001] * 3)


def test_missing_returns_are_zero_and_flagged():
    signal = pd.Series([1.0, 1.0, 1.0], index=idx(3))
    returns = pd.Series([0.0, np.nan, 0.1], index=idx(3))
    result = run_backtest(signal, returns, cost_bps=0)
    assert result["invalid_return"].tolist() == [False, True, False]
    assert result["equity"].iloc[-1] == pytest.approx(11_000)


def test_evaluation_window_charges_initial_entry():
    signal = pd.Series([1.0] * 5, index=idx(5))
    returns = pd.Series([0.0] * 5, index=idx(5))
    result = buy_and_hold(returns, cost_bps=5, start=idx(5)[2])
    assert len(result) == 3
    assert result["turnover"].iloc[0] == 1
    assert result["cost"].sum() == pytest.approx(0.0005)
    assert run_backtest(signal, returns, cost_bps=5, start=idx(5)[2])["turnover"].iloc[0] == 1


def test_no_trade_scenario():
    signal = pd.Series([0.0] * 4, index=idx(4))
    returns = pd.Series([0.01, -0.02, 0.03, 0.0], index=idx(4))
    result = run_backtest(signal, returns)
    assert result["equity"].eq(10_000).all()
    assert extract_trades(result).empty


def test_trade_extraction_with_open_trade():
    signal = pd.Series([1.0, 1.0, 0.0, 0.0, 1.0, 1.0], index=idx(6))
    returns = pd.Series([0.0, 0.10, 0.10, 0.0, 0.0, -0.10], index=idx(6))
    trades = extract_trades(run_backtest(signal, returns, cost_bps=0, execution_delay=1))
    assert len(trades) == 2
    first, second = trades.iloc[0], trades.iloc[1]
    assert first["complete"] and first["holding_days"] == 2
    assert first["return"] == pytest.approx(1.1 * 1.1 - 1)
    assert not second["complete"] and second["return"] == pytest.approx(-0.10)


def test_default_delay_fills_at_next_close():
    signal = pd.Series([1.0, 0.0, 0.0, 0.0], index=idx(4))
    returns = pd.Series([0.0, 0.0, 0.10, 0.0], index=idx(4))
    result = run_backtest(signal, returns, cost_bps=0)
    # Signal at close of day 0, filled at close of day 1, earns day 2's return.
    assert list(result["position"]) == [0, 0, 1, 0]
    assert result["equity"].iloc[-1] == pytest.approx(11_000)
