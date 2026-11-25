import numpy as np
import pandas as pd
import pytest

from src.backtest import run_backtest
from src.metrics import (cagr, calmar_ratio, max_drawdown, performance_summary, sharpe_ratio, sortino_ratio,
                         trade_statistics)
from src.visualization import normalize_to_100


def test_max_drawdown_manual():
    equity = pd.Series([100, 120, 90, 130, 65])
    assert max_drawdown(equity) == pytest.approx(65 / 130 - 1)


def test_sharpe_ratio_manual():
    returns = pd.Series([0.01, -0.01, 0.02, 0.0])
    expected = returns.mean() / returns.std(ddof=1) * np.sqrt(252)
    assert sharpe_ratio(returns) == pytest.approx(expected)


def test_sharpe_and_sortino_undefined_for_zero_volatility():
    flat = pd.Series([0.0] * 10)
    assert np.isnan(sharpe_ratio(flat))
    assert np.isnan(sortino_ratio(flat))
    assert np.isnan(sortino_ratio(pd.Series([0.01, 0.02, 0.03])))  # no downside


def test_cagr_one_year_of_trading_days():
    equity = pd.Series(np.linspace(10_000, 11_000, 252))
    assert cagr(equity, 10_000) == pytest.approx(0.10)


def test_calmar_undefined_without_drawdown():
    assert np.isnan(calmar_ratio(0.1, 0.0))
    assert calmar_ratio(0.1, -0.2) == pytest.approx(0.5)


def test_trade_statistics_win_rate_and_profit_factor():
    trades = pd.DataFrame({"return": [0.10, -0.05, 0.02, -0.01], "holding_days": [3, 2, 1, 4],
                           "complete": [True, True, True, False]})
    stats = trade_statistics(trades)
    assert stats["completed_trades"] == 3
    assert stats["win_rate"] == pytest.approx(2 / 3)
    assert stats["profit_factor"] == pytest.approx(0.12 / 0.05)
    assert stats["open_trade_at_end"]


def test_trade_statistics_no_trades():
    stats = trade_statistics(pd.DataFrame(columns=["return", "holding_days", "complete"]))
    assert stats["completed_trades"] == 0
    assert np.isnan(stats["win_rate"]) and np.isnan(stats["profit_factor"])


def test_performance_summary_no_trade_backtest():
    index = pd.date_range("2024-01-01", periods=30, freq="B")
    result = run_backtest(pd.Series(0.0, index=index), pd.Series(0.01, index=index))
    summary = performance_summary(result, 10_000)
    assert summary["total_return"] == 0
    assert summary["completed_trades"] == 0
    assert np.isnan(summary["sharpe"])
    assert summary["exposure"] == 0


def test_normalize_to_100_requires_positive_base():
    series = pd.Series([np.nan, 0.0, 50.0, 100.0])
    assert normalize_to_100(series).iloc[-1] == pytest.approx(200.0)
    with pytest.raises(ValueError):
        normalize_to_100(pd.Series([0.0, -1.0]))
