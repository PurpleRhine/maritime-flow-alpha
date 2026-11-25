import numpy as np
import pandas as pd
import pytest

from src.correlation import cross_correlation, effective_sample_size


def test_cross_correlation_lag_convention_positive_means_x_leads():
    rng = np.random.default_rng(1)
    index = pd.date_range("2024-01-01", periods=400, freq="D")
    x = pd.Series(rng.normal(size=400), index=index)
    y = x.shift(3)  # y copies x three observations later -> x leads by 3
    ccf = cross_correlation(x, y, max_lag=5)
    assert ccf["correlation"].idxmax() == 3
    assert ccf.loc[3, "correlation"] == pytest.approx(1.0)


def test_effective_sample_size_shrinks_for_persistent_series():
    rng = np.random.default_rng(2)
    n = 2000
    white = pd.Series(rng.normal(size=n))
    other = pd.Series(rng.normal(size=n))
    assert effective_sample_size(white, other) == pytest.approx(n, rel=0.15)
    persistent_a = white.rolling(20).mean()
    persistent_b = other.rolling(20).mean()
    assert effective_sample_size(persistent_a, persistent_b) < n / 5
