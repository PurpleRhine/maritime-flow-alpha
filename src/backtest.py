"""Lightweight vectorized backtest for daily signals.

Timing convention
-----------------
``signal_t`` is decided at the close of trading day t. With ``execution_delay = d`` the position
held over the return interval (t+d-1, t+d] equals ``signal_t``::

    position_t = signal_{t-d}            (d >= 1, otherwise the signal would see its own return)
    gross_t    = position_t * r_t
    cost_t     = |position_t - position_{t-1}| * cost_bps / 10_000
    cash_t     = (1 - |position_t|) * cash_rate / periods_per_year
    net_t      = gross_t + cash_t - cost_t
    equity_t   = capital * prod_{s <= t} (1 + net_s)

``d = 1`` means filling at the same close the signal was computed on (optimistic for close-based
inputs); ``d = 2`` means filling at the next day's close (the project's default).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def run_backtest(signal: pd.Series, returns: pd.Series, cost_bps: float = 5.0, execution_delay: int = 2,
                 initial_capital: float = 10_000.0, cash_rate_annual: float = 0.0,
                 periods_per_year: int = 252, start=None, end=None) -> pd.DataFrame:
    """Run one strategy. Signals are shifted on the full history, then the window [start, end] is evaluated.

    Returns that are undefined (NaN, e.g. across the negative WTI print) are treated as 0 for the
    strategy *and* any benchmark run through this function; such days are flagged in ``invalid_return``.
    Entering the initial position at the window start is charged as turnover.
    """
    if execution_delay < 1:
        raise ValueError("execution_delay must be >= 1 trading day; 0 would use the return the signal was computed from")
    if not signal.index.equals(returns.index):
        raise ValueError("signal and returns must share the same index")
    if signal.dropna().abs().gt(1).any():
        raise ValueError("Positions must lie in [-1, 1]: leverage is not supported")

    position = signal.shift(execution_delay).fillna(0.0)
    window = slice(start, end)
    position = position.loc[window]
    asset_return = returns.loc[window]
    if position.empty:
        raise ValueError(f"Empty evaluation window {start} - {end}")

    invalid = asset_return.isna()
    asset_return = asset_return.fillna(0.0)
    turnover = position.diff().abs()
    turnover.iloc[0] = abs(position.iloc[0])
    cost = turnover * cost_bps / 10_000.0
    cash = (1.0 - position.abs()) * cash_rate_annual / periods_per_year
    gross = position * asset_return
    net = gross + cash - cost
    equity = initial_capital * (1.0 + net).cumprod()
    previous_equity = equity.shift(1).fillna(initial_capital)

    return pd.DataFrame({
        "position": position,
        "asset_return": asset_return,
        "invalid_return": invalid,
        "turnover": turnover,
        "cost": cost,
        "cost_usd": cost * previous_equity,
        "gross_return": gross,
        "net_return": net,
        "equity": equity,
        "cumulative_return": equity / initial_capital - 1.0,
        "drawdown": equity / equity.cummax() - 1.0,
    })


def buy_and_hold(returns: pd.Series, **kwargs) -> pd.DataFrame:
    """Always long; pays the entry cost once at the window start."""
    return run_backtest(pd.Series(1.0, index=returns.index), returns, **kwargs)


def cash(returns: pd.Series, **kwargs) -> pd.DataFrame:
    return run_backtest(pd.Series(0.0, index=returns.index), returns, **kwargs)


def extract_trades(result: pd.DataFrame) -> pd.DataFrame:
    """One row per contiguous non-zero position segment of constant sign.

    The trade return compounds net daily returns while the position is held and includes the
    exit cost charged on the following day. A segment still open at the window end is ``complete=False``.
    """
    position = result["position"]
    side = np.sign(position)
    segment_id = (side != side.shift(1)).cumsum()
    trades = []
    for _, segment in result[side != 0].groupby(segment_id[side != 0]):
        last_date = segment.index[-1]
        following = result.index.get_indexer([last_date])[0] + 1
        complete = following < len(result)
        exit_cost = float(result["cost"].iloc[following]) if complete else 0.0
        # The exit-day cost is |old - new|; for a long-to-short flip only the half closing this trade counts.
        if complete and abs(float(result["position"].iloc[following])) > 0:
            exit_cost *= abs(float(segment["position"].iloc[-1])) / float(result["turnover"].iloc[following])
        trade_return = float((1.0 + segment["net_return"]).prod() * (1.0 - exit_cost) - 1.0)
        trades.append({
            "entry_date": segment.index[0],
            "exit_date": result.index[following] if complete else pd.NaT,
            "last_held": last_date,
            "side": "long" if segment["position"].iloc[0] > 0 else "short",
            "holding_days": len(segment),
            "return": trade_return,
            "complete": complete,
        })
    columns = ["entry_date", "exit_date", "last_held", "side", "holding_days", "return", "complete"]
    return pd.DataFrame(trades, columns=columns)


def run_strategy_set(frame: pd.DataFrame, returns: pd.Series | None = None, start=None, end=None,
                     **kwargs) -> dict[str, pd.DataFrame]:
    """Backtest A, B, C plus buy-and-hold and cash on a common window."""
    returns = frame["return"] if returns is None else returns
    results = {
        key: run_backtest(frame[f"signal_{key}"], returns, start=start, end=end, **kwargs)
        for key in ("A", "B", "C")
    }
    results["Buy & hold"] = buy_and_hold(returns, start=start, end=end, **kwargs)
    results["Cash"] = cash(returns, start=start, end=end, **kwargs)
    return results
