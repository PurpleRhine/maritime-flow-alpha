"""Performance metrics. Definitions (r_t = daily net return, N = number of days, P = 252):

total return      = E_N / E_0 - 1
CAGR              = (E_N / E_0)^(P / N) - 1
annual volatility = std(r_t, ddof=1) * sqrt(P)
Sharpe            = mean(r_t - rf_t) / std(r_t - rf_t) * sqrt(P)
Sortino           = mean(r_t - rf_t) * P / (sqrt(mean(min(r_t - rf_t, 0)^2)) * sqrt(P))
max drawdown      = min_t (E_t / max_{s<=t} E_s - 1)
Calmar            = CAGR / |max drawdown|
win rate          = share of completed trades with return > 0
profit factor     = sum of winning trade returns / |sum of losing trade returns|
exposure          = mean(|position_t|)
annual turnover   = sum(|position_t - position_{t-1}|) * P / N

Undefined ratios (zero volatility, no drawdown, no trades) are returned as NaN, never as 0 or inf.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .backtest import extract_trades


def total_return(equity: pd.Series, initial_capital: float) -> float:
    return float(equity.iloc[-1] / initial_capital - 1.0)


def cagr(equity: pd.Series, initial_capital: float, periods_per_year: int = 252) -> float:
    growth = equity.iloc[-1] / initial_capital
    if growth <= 0:
        return -1.0
    return float(growth ** (periods_per_year / len(equity)) - 1.0)


def annualized_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
    return float(returns.std(ddof=1) * np.sqrt(periods_per_year)) if len(returns) > 1 else float("nan")


def sharpe_ratio(returns: pd.Series, risk_free_daily: float = 0.0, periods_per_year: int = 252) -> float:
    excess = returns - risk_free_daily
    std = excess.std(ddof=1)
    if len(excess) < 2 or not np.isfinite(std) or std < 1e-12:
        return float("nan")
    return float(excess.mean() / std * np.sqrt(periods_per_year))


def sharpe_standard_error(sharpe_annual: float, n_obs: int, periods_per_year: int = 252) -> float:
    """Approximate SE of an annualized Sharpe ratio under i.i.d. returns (Lo, 2002)."""
    if not np.isfinite(sharpe_annual) or n_obs < 2:
        return float("nan")
    daily = sharpe_annual / np.sqrt(periods_per_year)
    return float(np.sqrt((1 + 0.5 * daily ** 2) / n_obs) * np.sqrt(periods_per_year))


def sortino_ratio(returns: pd.Series, risk_free_daily: float = 0.0, periods_per_year: int = 252) -> float:
    excess = returns - risk_free_daily
    downside = np.sqrt((np.minimum(excess, 0.0) ** 2).mean())
    if len(excess) < 2 or downside < 1e-12:
        return float("nan")
    return float(excess.mean() * periods_per_year / (downside * np.sqrt(periods_per_year)))


def max_drawdown(equity: pd.Series) -> float:
    return float((equity / equity.cummax() - 1.0).min())


def calmar_ratio(cagr_value: float, max_dd: float) -> float:
    return float(cagr_value / abs(max_dd)) if max_dd < 0 else float("nan")


def trade_statistics(trades: pd.DataFrame) -> dict:
    completed = trades.loc[trades["complete"]] if not trades.empty else trades
    stats = {
        "completed_trades": int(len(completed)),
        "open_trade_at_end": bool((~trades["complete"]).any()) if not trades.empty else False,
        "win_rate": float("nan"),
        "profit_factor": float("nan"),
        "avg_holding_days": float(trades["holding_days"].mean()) if not trades.empty else float("nan"),
    }
    if len(completed):
        wins = completed.loc[completed["return"] > 0, "return"].sum()
        losses = completed.loc[completed["return"] < 0, "return"].sum()
        stats["win_rate"] = float((completed["return"] > 0).mean())
        stats["profit_factor"] = float(wins / abs(losses)) if losses < 0 else float("nan")
    return stats


def performance_summary(result: pd.DataFrame, initial_capital: float, cash_rate_annual: float = 0.0,
                        periods_per_year: int = 252) -> dict:
    """All headline metrics for one backtest result (see module docstring for definitions)."""
    returns = result["net_return"]
    equity = result["equity"]
    rf_daily = cash_rate_annual / periods_per_year
    n_obs = len(result)
    cagr_value = cagr(equity, initial_capital, periods_per_year)
    mdd = max_drawdown(equity)
    sharpe = sharpe_ratio(returns, rf_daily, periods_per_year)
    summary = {
        "start": result.index[0].date(),
        "end": result.index[-1].date(),
        "days": n_obs,
        "total_return": total_return(equity, initial_capital),
        "cagr": cagr_value,
        "annual_volatility": annualized_volatility(returns, periods_per_year),
        "sharpe": sharpe,
        "sharpe_se": sharpe_standard_error(sharpe, n_obs, periods_per_year),
        "sortino": sortino_ratio(returns, rf_daily, periods_per_year),
        "max_drawdown": mdd,
        "calmar": calmar_ratio(cagr_value, mdd),
        "exposure": float(result["position"].abs().mean()),
        "annual_turnover": float(result["turnover"].sum() * periods_per_year / n_obs),
        "total_costs_usd": float(result["cost_usd"].sum()),
        "final_equity": float(equity.iloc[-1]),
        "invalid_return_days": int(result["invalid_return"].sum()),
    }
    summary.update(trade_statistics(extract_trades(result)))
    return summary


def performance_table(results: dict[str, pd.DataFrame], initial_capital: float,
                      cash_rate_annual: float = 0.0, periods_per_year: int = 252) -> pd.DataFrame:
    rows = {name: performance_summary(result, initial_capital, cash_rate_annual, periods_per_year)
            for name, result in results.items()}
    return pd.DataFrame(rows).T


def annual_returns(results: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Calendar-year compounded net returns per strategy (partial first/last years included)."""
    table = {
        name: (1.0 + result["net_return"]).groupby(result.index.year).prod() - 1.0
        for name, result in results.items()
    }
    frame = pd.DataFrame(table)
    frame.index.name = "year"
    return frame
