# Research summary (generated 2026-11-26)

All numbers below are produced by `python run_research.py` from the cached raw data. Spot-price backtests are theoretical (FRED spot assessments are not directly tradable).

## Key results

- Primary pair Strait of Hormuz / Brent, full period: Sharpe A -0.23, B 0.12, C -0.58 vs buy-and-hold 0.34 (SE about 0.36).
- Strategy Sharpe above buy-and-hold in 19 of 36 pair x split x strategy cells.
- Same-day correlation of tanker flow changes and oil returns ranges from -0.030 to 0.021 across the four pairs.
- Best development cell for Strategy A (vol 5, Z 30): Sharpe 1.16 in development, -0.36 in validation.
- Strategy B Sharpe with weekly-release data 0.12 vs 0.36 with an optimistic 1d lag.

## Data

| series                        | grid         | first      | last       |   observations |   missing |   zero_values |   non_positive |
|:------------------------------|:-------------|:-----------|:-----------|---------------:|----------:|--------------:|---------------:|
| hormuz_n_tanker               | calendar day | 2019-01-01 | 2026-11-22 |           2883 |         0 |            79 |             79 |
| hormuz_capacity_tanker        | calendar day | 2019-01-01 | 2026-11-22 |           2883 |         0 |           121 |            121 |
| hormuz_n_total                | calendar day | 2019-01-01 | 2026-11-22 |           2883 |         0 |            14 |             14 |
| bab_el_mandeb_n_tanker        | calendar day | 2019-01-01 | 2026-11-22 |           2883 |         0 |             0 |              0 |
| bab_el_mandeb_capacity_tanker | calendar day | 2019-01-01 | 2026-11-22 |           2883 |         0 |             4 |              4 |
| bab_el_mandeb_n_total         | calendar day | 2019-01-01 | 2026-11-22 |           2883 |         0 |             0 |              0 |
| prices_brent                  | trading day  | 2019-01-02 | 2026-11-24 |           2003 |        57 |             0 |              0 |
| prices_wti                    | trading day  | 2019-01-02 | 2026-11-24 |           1976 |        84 |             0 |              1 |

Raw-data vintage (SHA-256 of the cached raw files; a later download can differ because PortWatch adds weeks and may revise history):

| file                      | retrieved_utc             | coverage                 | sha256              |
|:--------------------------|:--------------------------|:-------------------------|:--------------------|
| portwatch_chokepoints.csv | 2026-11-25T21:13:04+00:00 | 2019-01-01 to 2026-11-22 | 58b89e4b955fd834... |
| fred_DCOILBRENTEU.csv     | 2026-11-25T21:15:21+00:00 | 1987-05-20 to 2026-11-24 | dd47c124a88765a6... |
| fred_DCOILWTICO.csv       | 2026-11-25T21:15:22+00:00 | 1986-01-02 to 2026-11-24 | 44e1fa56d9583b71... |
| gpr_daily.xls             | 2026-11-25T21:19:21+00:00 | see file                 | 65e2da878d91ecd8... |

Evaluation start after warm-up: **2019-05-21**; splits: development 2019-05-21 to 2022-12-31, validation 2023-01-01 to 2024-12-31, holdout 2025-01-01 to 2026-11-24.

## Headline backtest - Strait of Hormuz / Brent (full period, 5 bp, weekly-release availability, fill at next close)

|                         | Total return   | CAGR    | Ann. vol   | Sharpe (SE)   | Sortino   | Max DD   | Calmar   |   Trades | Win rate   | Profit factor   | Avg hold (d)   | Exposure   |   Turnover/yr |   Costs (USD) |
|:------------------------|:---------------|:--------|:-----------|:--------------|:----------|:---------|:---------|---------:|:-----------|:----------------|:---------------|:-----------|--------------:|--------------:|
| A: Volatility crossover | -57.2 %        | -10.6 % | 29.6 %     | -0.23 (0.36)  | -0.31     | -77.1 %  | -0.14    |      118 | 44.9 %     | 0.86            | 7.9            | 49.1 %     |          31.4 |           895 |
| B: Flow momentum        | -16.2 %        | -2.3 %  | 36.5 %     | 0.12 (0.36)   | 0.17      | -65.9 %  | -0.03    |       87 | 52.9 %     | 1.11            | 10.8           | 49.8 %     |          23.1 |           770 |
| C: Combined             | -68.0 %        | -14.0 % | 21.8 %     | -0.58 (0.36)  | -0.72     | -76.6 %  | -0.18    |       95 | 50.5 %     | 0.69            | 5.4            | 27.4 %     |          25.3 |           643 |
| Buy & hold              | 25.3 %         | 3.0 %   | 56.0 %     | 0.34 (0.36)   | 0.49      | -87.5 %  | 0.03     |        0 | n/a        | n/a             | 1905.0         | 100.0 %    |           0.1 |             5 |
| Cash                    | 0.0 %          | 0.0 %   | 0.0 %      | n/a (n/a)     | n/a       | 0.0 %    | n/a      |        0 | n/a        | n/a             | n/a            | 0.0 %      |           0   |             0 |

## Chronological splits (primary pair)

Sharpe ratio:

| strategy   | development   | validation   | holdout   |
|:-----------|:--------------|:-------------|:----------|
| A          | -0.13         | -0.63        | -0.17     |
| B          | -0.01         | 0.50         | 0.16      |
| Buy & hold | 0.39          | -0.02        | 0.47      |
| C          | -0.55         | 0.27         | -1.13     |
| Cash       | n/a           | n/a          | n/a       |

CAGR:

| strategy   | development   | validation   | holdout   |
|:-----------|:--------------|:-------------|:----------|
| A          | -8.8 %        | -13.5 %      | -10.9 %   |
| B          | -8.3 %        | 8.9 %        | -1.7 %    |
| Buy & hold | 3.4 %         | -5.1 %       | 11.5 %    |
| C          | -14.4 %       | 2.7 %        | -28.1 %   |
| Cash       | 0.0 %         | 0.0 %        | 0.0 %     |

## All chokepoint / benchmark combinations (Sharpe by split)

|                                          |   development |   validation |   holdout |
|:-----------------------------------------|--------------:|-------------:|----------:|
| ('hormuz', 'brent', 'A')                 |         -0.13 |        -0.63 |     -0.17 |
| ('hormuz', 'brent', 'B')                 |         -0.01 |         0.5  |      0.16 |
| ('hormuz', 'brent', 'C')                 |         -0.55 |         0.27 |     -1.13 |
| ('hormuz', 'brent', 'Buy & hold')        |          0.39 |        -0.02 |      0.47 |
| ('hormuz', 'wti', 'A')                   |          0.22 |        -0.63 |      0.47 |
| ('hormuz', 'wti', 'B')                   |          0.06 |         0.71 |     -0.15 |
| ('hormuz', 'wti', 'C')                   |          0.07 |         0.63 |     -0.86 |
| ('hormuz', 'wti', 'Buy & hold')          |          0.47 |        -0    |      0.38 |
| ('bab_el_mandeb', 'brent', 'A')          |          0.06 |         0.18 |      0.87 |
| ('bab_el_mandeb', 'brent', 'B')          |          0.76 |         0.35 |      0.8  |
| ('bab_el_mandeb', 'brent', 'C')          |          0.4  |         1.25 |      0.89 |
| ('bab_el_mandeb', 'brent', 'Buy & hold') |          0.39 |        -0.02 |      0.47 |
| ('bab_el_mandeb', 'wti', 'A')            |          0.76 |        -0.23 |      0.98 |
| ('bab_el_mandeb', 'wti', 'B')            |          0.42 |         0.21 |      0.33 |
| ('bab_el_mandeb', 'wti', 'C')            |          0.66 |         1.29 |      1.27 |
| ('bab_el_mandeb', 'wti', 'Buy & hold')   |          0.47 |        -0    |      0.38 |

Strategy Sharpe above buy-and-hold Sharpe in **19 of 36** strategy x pair x split cells.

## Correlation and lead-lag

Lag convention: corr(tanker_t, oil_{t+k}); k > 0 means tanker data lead. `lags_outside_band_positive` counts lags k = 1..30 whose |correlation| exceeds the i.i.d. 95 % band (about 1.5 of 30 expected by chance; more for autocorrelated series). `n_eff` is Bartlett's autocorrelation-adjusted sample size and `pearson_p_adj` the p-value using it.

| pair                     | sample   | relation                          |    n |    n_eff |   pearson |   pearson_p |   pearson_p_adj |   spearman |   max_abs_ccf_lag |   max_abs_ccf |   ccf_band |   lags_outside_band_positive |
|:-------------------------|:---------|:----------------------------------|-----:|---------:|----------:|------------:|----------------:|-----------:|------------------:|--------------:|-----------:|-----------------------------:|
| Strait of Hormuz / Brent | full     | levels (7d mean traffic vs price) | 1998 |   40.111 |    -0.138 |       0.000 |           0.395 |      0.231 |                 2 |        -0.140 |      0.044 |                           30 |
| Strait of Hormuz / Brent | full     | flow change vs return             | 1997 | 1997.000 |    -0.030 |       0.184 |           0.184 |     -0.011 |                 4 |        -0.080 |      0.044 |                            5 |
| Strait of Hormuz / Brent | full     | tanker vol Z vs oil vol Z         | 1905 |  363.371 |     0.050 |       0.028 |           0.338 |      0.032 |                26 |         0.158 |      0.045 |                           30 |
| Strait of Hormuz / Brent | pre-2026 | levels (7d mean traffic vs price) | 1772 |   41.741 |     0.481 |       0.000 |           0.001 |      0.546 |                23 |         0.487 |      0.047 |                           30 |
| Strait of Hormuz / Brent | pre-2026 | flow change vs return             | 1771 | 1760.202 |    -0.013 |       0.577 |           0.578 |     -0.010 |                23 |         0.054 |      0.047 |                            1 |
| Strait of Hormuz / Brent | pre-2026 | tanker vol Z vs oil vol Z         | 1679 |  338.596 |    -0.043 |       0.081 |           0.434 |     -0.038 |               -14 |        -0.143 |      0.048 |                           23 |
| Strait of Hormuz / WTI   | full     | levels (7d mean traffic vs price) | 1971 |   39.016 |    -0.072 |       0.001 |           0.665 |      0.258 |                 2 |        -0.073 |      0.044 |                           19 |
| Strait of Hormuz / WTI   | full     | flow change vs return             | 1969 | 1969.000 |    -0.028 |       0.209 |           0.209 |      0.002 |                 4 |        -0.072 |      0.044 |                            4 |
| Strait of Hormuz / WTI   | full     | tanker vol Z vs oil vol Z         | 1877 |  354.470 |     0.072 |       0.002 |           0.179 |      0.066 |                18 |         0.104 |      0.045 |                           30 |
| Strait of Hormuz / WTI   | pre-2026 | levels (7d mean traffic vs price) | 1747 |   41.279 |     0.517 |       0.000 |           0.001 |      0.578 |                12 |         0.523 |      0.047 |                           30 |
| Strait of Hormuz / WTI   | pre-2026 | flow change vs return             | 1745 | 1720.215 |    -0.003 |       0.892 |           0.892 |      0.012 |                 8 |        -0.051 |      0.047 |                            1 |
| Strait of Hormuz / WTI   | pre-2026 | tanker vol Z vs oil vol Z         | 1653 |  334.451 |    -0.016 |       0.516 |           0.771 |     -0.004 |               -15 |        -0.137 |      0.048 |                           19 |
| Bab el-Mandeb / Brent    | full     | levels (7d mean traffic vs price) | 1998 |   39.838 |     0.043 |       0.055 |           0.793 |      0.066 |               -30 |         0.095 |      0.044 |                            0 |
| Bab el-Mandeb / Brent    | full     | flow change vs return             | 1997 | 1997.000 |     0.001 |       0.971 |           0.971 |     -0.011 |               -13 |        -0.040 |      0.044 |                            0 |
| Bab el-Mandeb / Brent    | full     | tanker vol Z vs oil vol Z         | 1905 |  510.654 |     0.022 |       0.336 |           0.619 |      0.014 |               -21 |         0.096 |      0.045 |                            8 |
| Bab el-Mandeb / Brent    | pre-2026 | levels (7d mean traffic vs price) | 1772 |   34.569 |     0.227 |       0.000 |           0.192 |      0.253 |               -29 |         0.249 |      0.047 |                           30 |
| Bab el-Mandeb / Brent    | pre-2026 | flow change vs return             | 1771 | 1755.890 |    -0.010 |       0.667 |           0.668 |     -0.015 |                10 |         0.056 |      0.047 |                            1 |
| Bab el-Mandeb / Brent    | pre-2026 | tanker vol Z vs oil vol Z         | 1679 |  495.554 |     0.057 |       0.019 |           0.203 |      0.040 |               -19 |         0.104 |      0.048 |                            1 |
| Bab el-Mandeb / WTI      | full     | levels (7d mean traffic vs price) | 1971 |   38.814 |     0.054 |       0.017 |           0.746 |      0.049 |               -30 |         0.100 |      0.044 |                           30 |
| Bab el-Mandeb / WTI      | full     | flow change vs return             | 1969 | 1969.000 |     0.021 |       0.344 |           0.344 |     -0.001 |               -19 |         0.057 |      0.044 |                            0 |
| Bab el-Mandeb / WTI      | full     | tanker vol Z vs oil vol Z         | 1877 |  510.642 |    -0.006 |       0.792 |           0.891 |     -0.016 |               -22 |         0.073 |      0.046 |                            6 |
| Bab el-Mandeb / WTI      | pre-2026 | levels (7d mean traffic vs price) | 1747 |   34.117 |     0.205 |       0.000 |           0.244 |      0.225 |               -30 |         0.228 |      0.047 |                           30 |
| Bab el-Mandeb / WTI      | pre-2026 | flow change vs return             | 1745 | 1745.000 |     0.010 |       0.688 |           0.688 |     -0.004 |               -14 |        -0.070 |      0.047 |                            0 |
| Bab el-Mandeb / WTI      | pre-2026 | tanker vol Z vs oil vol Z         | 1653 |  485.125 |     0.040 |       0.107 |           0.383 |      0.013 |               -21 |         0.083 |      0.049 |                            0 |

## Geopolitical-risk regimes (Caldara-Iacoviello GPR, point-in-time threshold)

| pair                     | sample   | relation                  | regime           |        n |    n_eff |   pearson |   pearson_p |   pearson_p_adj |
|:-------------------------|:---------|:--------------------------|:-----------------|---------:|---------:|----------:|------------:|----------------:|
| Strait of Hormuz / Brent | full     | flow change vs return     | high-risk regime |  547.000 |  547.000 |     0.016 |       0.703 |           0.703 |
| Strait of Hormuz / Brent | full     | flow change vs return     | normal regime    | 1307.000 | 1307.000 |    -0.061 |       0.026 |           0.026 |
| Strait of Hormuz / Brent | full     | tanker vol Z vs oil vol Z | high-risk regime |  547.000 |   84.045 |     0.299 |       0.000 |           0.006 |
| Strait of Hormuz / Brent | full     | tanker vol Z vs oil vol Z | normal regime    | 1307.000 |  296.721 |    -0.032 |       0.248 |           0.583 |
| Strait of Hormuz / Brent | pre-2026 | flow change vs return     | high-risk regime |  473.000 |  462.379 |    -0.079 |       0.085 |           0.088 |
| Strait of Hormuz / Brent | pre-2026 | flow change vs return     | normal regime    | 1155.000 | 1151.189 |    -0.003 |       0.916 |           0.916 |
| Strait of Hormuz / Brent | pre-2026 | tanker vol Z vs oil vol Z | high-risk regime |  473.000 |   98.187 |     0.163 |       0.000 |           0.108 |
| Strait of Hormuz / Brent | pre-2026 | tanker vol Z vs oil vol Z | normal regime    | 1155.000 |  244.735 |    -0.087 |       0.003 |           0.173 |
| Strait of Hormuz / WTI   | full     | flow change vs return     | high-risk regime |  545.000 |  545.000 |    -0.048 |       0.263 |           0.263 |
| Strait of Hormuz / WTI   | full     | flow change vs return     | normal regime    | 1285.000 | 1285.000 |    -0.023 |       0.407 |           0.407 |
| Strait of Hormuz / WTI   | full     | tanker vol Z vs oil vol Z | high-risk regime |  545.000 |   75.868 |     0.263 |       0.000 |           0.022 |
| Strait of Hormuz / WTI   | full     | tanker vol Z vs oil vol Z | normal regime    | 1285.000 |  294.648 |     0.017 |       0.545 |           0.773 |
| Strait of Hormuz / WTI   | pre-2026 | flow change vs return     | high-risk regime |  469.000 |  442.179 |    -0.048 |       0.304 |           0.318 |
| Strait of Hormuz / WTI   | pre-2026 | flow change vs return     | normal regime    | 1137.000 | 1084.304 |     0.006 |       0.829 |           0.833 |
| Strait of Hormuz / WTI   | pre-2026 | tanker vol Z vs oil vol Z | high-risk regime |  469.000 |   85.615 |     0.121 |       0.009 |           0.269 |
| Strait of Hormuz / WTI   | pre-2026 | tanker vol Z vs oil vol Z | normal regime    | 1137.000 |  244.744 |    -0.036 |       0.227 |           0.577 |
| Bab el-Mandeb / Brent    | full     | flow change vs return     | high-risk regime |  547.000 |  547.000 |     0.004 |       0.923 |           0.923 |
| Bab el-Mandeb / Brent    | full     | flow change vs return     | normal regime    | 1307.000 | 1307.000 |    -0.000 |       0.989 |           0.989 |
| Bab el-Mandeb / Brent    | full     | tanker vol Z vs oil vol Z | high-risk regime |  547.000 |  167.050 |    -0.024 |       0.569 |           0.754 |
| Bab el-Mandeb / Brent    | full     | tanker vol Z vs oil vol Z | normal regime    | 1307.000 |  370.582 |     0.051 |       0.063 |           0.324 |
| Bab el-Mandeb / Brent    | pre-2026 | flow change vs return     | high-risk regime |  473.000 |  466.199 |    -0.007 |       0.876 |           0.876 |
| Bab el-Mandeb / Brent    | pre-2026 | flow change vs return     | normal regime    | 1155.000 | 1155.000 |    -0.012 |       0.682 |           0.682 |
| Bab el-Mandeb / Brent    | pre-2026 | tanker vol Z vs oil vol Z | high-risk regime |  473.000 |  143.200 |     0.005 |       0.913 |           0.952 |
| Bab el-Mandeb / Brent    | pre-2026 | tanker vol Z vs oil vol Z | normal regime    | 1155.000 |  358.549 |     0.090 |       0.002 |           0.089 |
| Bab el-Mandeb / WTI      | full     | flow change vs return     | high-risk regime |  545.000 |  545.000 |    -0.008 |       0.848 |           0.848 |
| Bab el-Mandeb / WTI      | full     | flow change vs return     | normal regime    | 1285.000 | 1257.094 |     0.028 |       0.322 |           0.327 |
| Bab el-Mandeb / WTI      | full     | tanker vol Z vs oil vol Z | high-risk regime |  545.000 |  167.320 |    -0.035 |       0.421 |           0.657 |
| Bab el-Mandeb / WTI      | full     | tanker vol Z vs oil vol Z | normal regime    | 1285.000 |  365.886 |     0.013 |       0.631 |           0.798 |
| Bab el-Mandeb / WTI      | pre-2026 | flow change vs return     | high-risk regime |  469.000 |  457.714 |    -0.012 |       0.798 |           0.800 |
| Bab el-Mandeb / WTI      | pre-2026 | flow change vs return     | normal regime    | 1137.000 | 1120.411 |     0.011 |       0.699 |           0.701 |
| Bab el-Mandeb / WTI      | pre-2026 | tanker vol Z vs oil vol Z | high-risk regime |  469.000 |  142.286 |    -0.004 |       0.930 |           0.962 |
| Bab el-Mandeb / WTI      | pre-2026 | tanker vol Z vs oil vol Z | normal regime    | 1137.000 |  349.939 |     0.068 |       0.022 |           0.206 |

| strategy   | regime                 |   days |   annualized_mean |   sharpe |
|:-----------|:-----------------------|-------:|------------------:|---------:|
| A          | high geopolitical risk |    536 |            -0.214 |   -0.767 |
| A          | normal                 |   1319 |             0.000 |    0.000 |
| B          | high geopolitical risk |    536 |            -0.092 |   -0.274 |
| B          | normal                 |   1319 |             0.136 |    0.358 |
| C          | high geopolitical risk |    536 |            -0.261 |   -1.211 |
| C          | normal                 |   1319 |            -0.076 |   -0.342 |
| Buy & hold | high geopolitical risk |    536 |             0.237 |    0.505 |
| Buy & hold | normal                 |   1319 |             0.205 |    0.343 |

## Parameter sensitivity (development and validation only - holdout never used for selection)

Strategy A, development - Sharpe:

|   vol_window |   30 |    60 |    90 |   180 |
|-------------:|-----:|------:|------:|------:|
|            5 | 1.16 |  1.03 |  0.14 |  0.33 |
|            7 | 0.97 |  0.56 | -0.1  | -0.03 |
|           14 | 0.33 |  0.41 | -0.27 | -0.42 |
|           21 | 0.76 |  0.01 | -0.42 | -0.27 |
|           30 | 0.17 | -0.52 | -0.48 | -0.51 |

Strategy A, validation - Sharpe:

|   vol_window |    30 |    60 |    90 |   180 |
|-------------:|------:|------:|------:|------:|
|            5 | -0.36 | -0.31 | -0.28 | -0.56 |
|            7 | -0.62 | -0.16 | -0.63 | -0.72 |
|           14 | -0.5  | -0.45 | -0.37 | -0.34 |
|           21 | -0.34 |  0.45 |  0.22 | -0.05 |
|           30 | -0.51 | -0.25 |  0.15 | -0.02 |

Strategy C, development - Sharpe:

|   vol_window |    30 |    60 |    90 |   180 |
|-------------:|------:|------:|------:|------:|
|            5 |  0.23 | -0.09 | -0.61 | -0.41 |
|            7 | -0.18 | -0.43 | -0.66 | -0.42 |
|           14 | -0.35 | -0.28 | -0.55 | -0.72 |
|           21 | -0.1  | -0.65 | -0.86 | -0.67 |
|           30 | -0.96 | -0.88 | -0.85 | -0.86 |

Strategy C, validation - Sharpe:

|   vol_window |    30 |   60 |   90 |   180 |
|-------------:|------:|-----:|-----:|------:|
|            5 |  0.66 | 0.37 | 0.3  |  0.27 |
|            7 |  0.02 | 0.38 | 0.27 | -0.1  |
|           14 |  0.11 | 0.22 | 0.41 |  0.42 |
|           21 |  0.09 | 0.43 | 0.6  |  0.55 |
|           30 | -0.02 | 0.15 | 0.59 |  0.45 |

Strategy B moving-average windows - Sharpe:

| ma_short/ma_long   |   development |   validation |
|:-------------------|--------------:|-------------:|
| 3/14               |          0.73 |         0.04 |
| 5/20               |          0.16 |         0.93 |
| 7/30               |         -0.01 |         0.5  |
| 14/60              |          0.05 |        -0.29 |
| 30/90              |          0.19 |        -0.46 |

## Cost, delay and data-availability sensitivity (full period, Sharpe)

|   cost_bps |     A |     B |     C |
|-----------:|------:|------:|------:|
|          0 | -0.18 |  0.15 | -0.52 |
|          2 | -0.2  |  0.14 | -0.54 |
|          5 | -0.23 |  0.12 | -0.58 |
|         10 | -0.28 |  0.09 | -0.64 |
|         20 | -0.39 |  0.02 | -0.75 |
|         50 | -0.71 | -0.17 | -1.09 |

|   execution_delay |     A |     B |     C |
|------------------:|------:|------:|------:|
|                 1 | -0.13 | -0.18 | -0.69 |
|                 2 | -0.23 |  0.12 | -0.58 |
|                 3 | -0.51 |  0.04 | -0.42 |
|                 5 | -0.11 |  0.14 | -0.27 |
|                10 | -0.19 | -0.13 | -0.38 |

| data_availability   |     A |     B |     C |
|:--------------------|------:|------:|------:|
| weekly release      | -0.23 |  0.12 | -0.58 |
| 1d lag              | -0.61 |  0.36 | -0.45 |
| 3d lag              | -0.41 | -0.19 | -0.7  |
| 7d lag              | -0.09 |  0.2  | -0.14 |
| 14d lag             | -0.22 | -0.13 | -0.21 |

## Long/short research extension (Sharpe by split)

| strategy   | development   | validation   | holdout   |
|:-----------|:--------------|:-------------|:----------|
| A          | -0.52         | -0.81        | -0.68     |
| B          | -0.41         | 0.73         | -0.23     |
| Buy & hold | 0.39          | -0.02        | 0.47      |
| C          | -0.77         | 0.25         | -1.58     |
| Cash       | n/a           | n/a          | n/a       |

## Investable proxy (ETF) backtest

Not run: ETF price data unavailable in this run.

## Data note: Hormuz 2026

Mean daily tanker transits through Hormuz: 37.0 (1 Jan - 27 Feb 2026) vs 2.3 (from 1 Mar 2026).
