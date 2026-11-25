"""Correlation and lead-lag analysis.

Lag convention: ``cross_correlation(x, y, k)`` = corr(x_t, y_{t+k}) on a common trading-day index.
A positive k means x (tanker traffic) *leads* y (oil) by k trading days; a negative k means oil leads.
Significance bands use the i.i.d. approximation +-1.96 / sqrt(n); autocorrelated or overlapping
series (moving averages, rolling volatilities) have far fewer effective observations, so these
bands are too narrow for them and only indicative.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .indicators import compute_maritime_indicators, compute_oil_indicators
from .preprocessing import simple_returns


def effective_sample_size(x: pd.Series, y: pd.Series, max_lag: int = 30) -> float:
    """Bartlett's approximation n_eff = n / (1 + 2 * sum_k rho_x(k) * rho_y(k)), k = 1..max_lag.

    Two persistent series (e.g. rolling volatilities) share far fewer independent observations than
    their length suggests; ignoring this makes ordinary correlation p-values far too small.
    """
    pair = pd.concat([x, y], axis=1).dropna()
    n = len(pair)
    if n < 3:
        return float("nan")
    a, b = pair.iloc[:, 0], pair.iloc[:, 1]
    lags = range(1, min(max_lag, n - 2) + 1)
    inflation = 1 + 2 * sum(a.autocorr(k) * b.autocorr(k) for k in lags)
    return float(np.clip(n / max(inflation, 1e-9), 3, n))


def adjusted_p_value(r: float, n_eff: float) -> float:
    """Two-sided p-value of a Pearson correlation using an effective sample size."""
    if not np.isfinite(r) or not np.isfinite(n_eff) or n_eff <= 2 or abs(r) >= 1:
        return float("nan")
    t = r * np.sqrt((n_eff - 2) / (1 - r ** 2))
    return float(2 * stats.t.sf(abs(t), n_eff - 2))


def correlation_summary(x: pd.Series, y: pd.Series) -> dict:
    pair = pd.concat([x, y], axis=1).dropna()
    if len(pair) < 3:
        return {"n": len(pair), "pearson": np.nan, "pearson_p": np.nan, "spearman": np.nan, "spearman_p": np.nan,
                "n_eff": np.nan, "pearson_p_adj": np.nan}
    pearson = stats.pearsonr(pair.iloc[:, 0], pair.iloc[:, 1])
    spearman = stats.spearmanr(pair.iloc[:, 0], pair.iloc[:, 1])
    n_eff = effective_sample_size(pair.iloc[:, 0], pair.iloc[:, 1])
    return {"n": len(pair), "pearson": float(pearson.statistic), "pearson_p": float(pearson.pvalue),
            "spearman": float(spearman.statistic), "spearman_p": float(spearman.pvalue),
            "n_eff": n_eff, "pearson_p_adj": adjusted_p_value(float(pearson.statistic), n_eff)}


def rolling_correlation(x: pd.Series, y: pd.Series, window: int) -> pd.Series:
    return x.rolling(window, min_periods=window).corr(y)


def cross_correlation(x: pd.Series, y: pd.Series, max_lag: int = 30, method: str = "pearson") -> pd.DataFrame:
    """corr(x_t, y_{t+k}) for k in [-max_lag, max_lag], with n and an i.i.d. 95 % band."""
    rows = []
    for lag in range(-max_lag, max_lag + 1):
        pair = pd.concat([x, y.shift(-lag)], axis=1).dropna()
        n = len(pair)
        corr = pair.iloc[:, 0].corr(pair.iloc[:, 1], method=method) if n > 2 else np.nan
        rows.append({"lag": lag, "correlation": corr, "n": n, "band": 1.96 / np.sqrt(n) if n else np.nan})
    return pd.DataFrame(rows).set_index("lag")


def lead_lag_matrix(pairs: dict[str, tuple[pd.Series, pd.Series]], max_lag: int = 30,
                    method: str = "pearson") -> pd.DataFrame:
    """Rows = labelled (x, y) pairs, columns = lags; values = cross-correlations."""
    return pd.DataFrame({label: cross_correlation(x, y, max_lag, method)["correlation"]
                         for label, (x, y) in pairs.items()}).T


def regime_correlations(x: pd.Series, y: pd.Series, regime: pd.Series) -> pd.DataFrame:
    """Pearson/Spearman correlation of x and y separately inside and outside a boolean regime."""
    aligned_regime = regime.reindex(x.index).astype("boolean")
    rows = {}
    for label, mask in (("high-risk regime", aligned_regime == True),  # noqa: E712 - nullable boolean
                        ("normal regime", aligned_regime == False)):   # noqa: E712
        rows[label] = correlation_summary(x[mask.fillna(False)], y[mask.fillna(False)])
    return pd.DataFrame(rows).T


def lead_lag_inputs(traffic: pd.DataFrame, prices: pd.DataFrame, region: str, benchmark: str,
                    measure: str = "n_tanker", vol_window: int = 7, zscore_window: int = 90,
                    smoothing: int = 7) -> pd.DataFrame:
    """Research series on the benchmark's trading days, sampled at the *same* date (no publication lag).

    This answers "does the information exist?", not "was it tradable?" - tradability is handled by
    the backtest's availability model.

    * ``flow_change``: change in log(1 + 7-day trailing mean of transits) between trading dates
    * ``oil_return``: simple return of the spot price
    * ``tanker_vol_z`` / ``oil_vol_z``: standardized rolling volatilities
    * ``traffic_level`` / ``price``: levels (non-stationary - correlations of levels are descriptive only)
    """
    price = prices[benchmark].dropna()
    returns = simple_returns(price)
    oil = compute_oil_indicators(price, returns, vol_window, zscore_window)
    maritime = compute_maritime_indicators(traffic[f"{region}_{measure}"], vol_window, zscore_window, [smoothing])
    sampled = maritime.reindex(price.index)
    smoothed_log = np.log1p(sampled[f"ma_{smoothing}"])
    return pd.DataFrame({
        "traffic_level": sampled[f"ma_{smoothing}"],
        "price": price,
        "flow_change": smoothed_log.diff(),
        "oil_return": returns,
        "tanker_vol_z": sampled["vol_z"],
        "oil_vol_z": oil["vol_z"],
    })
