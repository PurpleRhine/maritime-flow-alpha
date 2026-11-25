# Maritime Flow Alpha

**Does tanker traffic through the Strait of Hormuz and Bab el-Mandeb carry tradable information about crude oil prices?**

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)

This repository tests the question with daily AIS-based transit counts from IMF PortWatch (2019 to November
2026), Brent and WTI spot prices from FRED, and three transparent rule-based strategies. Every backtest
applies a publication-lag model and transaction costs, and uses a chronological train/validation/holdout split.

**Short answer: no robust edge.** Tanker flows show the large supply shocks clearly, including the 2026
near-closure of Hormuz. However, daily flow changes do not lead oil returns. On the primary market pair, no strategy beats
buy-and-hold over the full period or in the 2025-26 holdout. The only validation-period winner lost heavily in
development, and the one appealing in-sample parameter region fails in validation. The data are valuable
for *monitoring* supply disruptions, but in this sample they did not make prices predictable at a daily horizon.

![Hormuz 2026](results/figures/00_hormuz_2026_disruption.png)

*Strait of Hormuz tanker transits (top) and Brent/WTI spot prices (bottom), Sept 2025 to Nov 2026.
Transits fell from 37 per day (Jan to Feb 2026) to 2.3 per day from 1 March 2026, after US-Israeli strikes on
Iran on 28 February. Brent rose from 71 to 138 USD/bbl by 7 April.*

---

## Data foundation first: weekly log changes

Before testing any trading rule, the data should show *by eye* whether tanker traffic and oil prices
move together. `python explore_weekly.py` builds a weekly panel and writes the charts to
`results/figures/weekly/` and a check report to [`results/weekly_data_check.md`](results/weekly_data_check.md).
The dashboard page *Weekly data foundation* shows the same data interactively, with zoom and series toggles.

* **Week:** Saturday to Friday. Tanker traffic = sum of the 7 daily transits. Oil = last close of the
  week, normally Friday, so both weekly changes cover the same 7 days.
* **Weekly log change:** $\Delta \log x_t = \log(x_t / x_{t-1})$. It is unit-free, so transit counts and
  USD prices share one axis. Weekly log changes add up to the total change.
* **Quality flags:** incomplete first and last weeks are dropped. Weeks with fewer than 50 transits are
  flagged, because a change of a few ships there moves the log change a lot. This applies to Hormuz from
  March 2026.

![Weekly log changes](results/figures/weekly/w2_log_changes_hormuz_brent.png)

![Weekly scatter](results/figures/weekly/w3_scatter_brent.png)

What the weekly view shows:

* **Hormuz, 2019 to 2025:** tanker counts move about twice as much per week as Brent (standard
  deviation 0.13 vs 0.06). The weekly changes are uncorrelated, both in the same week (r = 0.01) and with
  the following week's oil move (r = -0.07).
* **Bab el-Mandeb:** the same picture, r between -0.09 and +0.03.
* **2026:** the clear joint move is the war week (tanker transits -88 %, Brent +34 % in the week to 6 March 2026).
  After that, Hormuz counts are too small to carry weekly information.

## 1. Key findings

All numbers come from `python run_research.py` (full output in [`results/research_summary.md`](results/research_summary.md)).
"Sharpe" is the annualized Sharpe ratio of daily net returns. Results on spot prices are theoretical.

1. **Supply shocks are clearly visible in the flow data.** Bab el-Mandeb tanker transits roughly halved
   from about 26 to about 11 per day after the Red Sea attacks began (Q4 2023 to Q1 2024) and have not recovered.
   Hormuz transits collapsed by about 94 % in March 2026 and stayed near zero through November 2026.
2. **Flow changes do not lead returns.** The correlation between daily changes in (7-day smoothed) tanker
   traffic and oil returns is between -0.03 and +0.02 for all four chokepoint/benchmark pairs. The largest
   lagged correlation is -0.08. For Hormuz, 4 to 5 of 30 positive lags exceed the naive 95 % band over the full
   sample (1.5 expected by chance), but only 1 of 30 before 2026. No lag is consistent across pairs or samples.
3. **Volatility co-moves only in high-risk regimes, and mostly because of 2026.** Over the full sample, the
   correlation of standardized Hormuz tanker volatility with Brent volatility is 0.05 (p = 0.34 after
   adjusting for autocorrelation). On days with elevated geopolitical risk (GPR index) it rises to
   0.30 (adjusted p = 0.006). Excluding 2026 it falls to 0.16 (adjusted p = 0.11). Bab el-Mandeb shows no such effect.
4. **The strategies do not beat buy-and-hold on the primary pair (Hormuz / Brent).** Full-period Sharpe
   ratios are -0.13 (A), -0.18 (B) and -0.69 (C), against 0.34 for buy-and-hold. Each estimate has a
   standard error of about 0.36. Across all 4 pairs and 3 splits, a strategy beats buy-and-hold on Sharpe in
   only 13 of 36 cells, fewer than half.
5. **The best in-sample result is a classic overfit.** In the development period, Strategy A with a 7-day
   volatility and 30-day Z-score window reaches a Sharpe of 1.24. The same cell scores -0.09 in validation.
   The default parameters were fixed before testing and were not changed after seeing this grid.
6. **Publication timing decides the result.** Strategy B (flow momentum) has a Sharpe of 0.60 if
   PortWatch data were available one day after the transit. Under the realistic weekly release it is -0.18.
   In March 2026 the market priced the Hormuz closure before the data could be used. Brent had
   already risen 8 % on the first trading day after the strikes. The first weekly release that moved
   the momentum signal arrived on 10 March, at a price of 90 USD/bbl.
7. **Brent reacted more strongly than WTI to the Hormuz disruption.** The Brent-WTI spread averaged
   4.4 USD/bbl in 2019 to 2025 and 14.6 USD/bbl in March to April 2026. From 27 Feb to 7 Apr 2026, Brent
   gained 94 % and WTI 71 %. This fits Brent's role as the seaborne benchmark. The statistical
   relationships to tanker flows are, however, almost identical for the two benchmarks.

## 2. Motivation: two chokepoints, two mechanisms

| | Strait of Hormuz | Bab el-Mandeb / Gulf of Aden |
|---|---|---|
| Role | Only sea exit of the Persian Gulf: Saudi, Iraqi, Emirati, Kuwaiti, Qatari and Iranian exports | Southern gate of the Red Sea and the Suez route between Asia/Middle East and Europe |
| Disruption channel | **Supply**: barrels cannot leave the Gulf | **Logistics**: rerouting around the Cape of Good Hope adds 10-14 days, freight and insurance cost |
| Expected price effect | Level shock to crude, strongest for the seaborne benchmark (Brent) | Mainly spreads, freight and delivery timing; small level effect |
| Mean tanker transits/day (2019-2026) | 46 | 17 |

The hypotheses tested here are that falling tanker traffic signals a supply shortfall (bullish for crude), and
that unusually *volatile* traffic signals uncertainty that oil volatility has not yet priced. Both are
hypotheses, not established facts.

## 3. Data

| Dataset | Source | Frequency | Coverage |
|---|---|---|---|
| Tanker transit calls and estimated tanker tonnage | [IMF PortWatch](https://portwatch.imf.org/) (UN Global Platform AIS), [dataset page](https://portwatch.imf.org/datasets/3da2b9ca97684916b75c4013f95d18ab/about) | calendar day, UTC | 2019-01-01 to 2026-11-22 |
| Brent spot (DCOILBRENTEU) | [FRED / U.S. EIA](https://fred.stlouisfed.org/series/DCOILBRENTEU) | trading day | 2019-01-02 to 2026-11-24 |
| WTI spot (DCOILWTICO) | [FRED / U.S. EIA](https://fred.stlouisfed.org/series/DCOILWTICO) | trading day | 2019-01-02 to 2026-11-24 |
| Daily Geopolitical Risk index | [Caldara and Iacoviello](https://www.matteoiacoviello.com/gpr.htm) | calendar day | 2019 to 2026-11-23 |

Everything is downloaded automatically, cached in `data/raw/` with a metadata sidecar, and never committed.
[`data/README.md`](data/README.md) documents the verified schema, licences and manual fallbacks. Important properties:

* **What "tanker" means.** PortWatch's tanker class covers crude, product and chemical tankers. No crude-only
  series exists, so counts are a *proxy* for crude flows. The tonnage field is a modelled payload estimate
  (deadweight tonnage x estimated utilization), not reported cargo. **No transit direction is
  published**, so inbound and outbound Gulf traffic cannot be separated.
* **Two clocks.** Maritime data are calendar-daily and prices are trading-daily, with different holidays for Brent and WTI.
  Maritime indicators are computed on the calendar grid and sampled on each benchmark's trading days.
* **Publication lag.** PortWatch updates weekly. At retrieval (Wednesday) the latest observation was the previous Sunday.
  The default model lets a Tuesday release carry data through Sunday. The exact historical schedule is an
  assumption, so it is stress-tested. AIS data can be revised and only the current vintage is available, so the results are
  **not point-in-time verified**.
* **Negative WTI.** On 20 April 2020 WTI spot printed -36.98 USD/bbl. A percentage return through a
  non-positive price is undefined, so that day is flagged and excluded. The next positive price is measured
  against the last positive one (-51 % on 21 April), so the crash is not silently skipped.
* **Not used for returns:** no synthetic data. An optional investable-proxy backtest on oil ETFs (BNO, USO) is
  implemented but was **not run**: the only free source tried, Yahoo Finance, rate-limited the requests (HTTP 429), and
  its terms restrict redistribution. Place a CSV in `data/raw/` to run it (see `data/README.md`).

## 4. Exploratory analysis

![Tanker traffic](results/figures/01_tanker_traffic.png)

Hormuz traffic is seasonal and shows a clear upward drift from 2020 to 2023, followed by the 2026 collapse.
Bab el-Mandeb shows a regime break in December 2023 to January 2024. That break is invisible in oil prices
(Red Sea panel below), which is consistent with a logistics shock rather than a supply shock.

![Normalized](results/figures/03_normalized_comparison.png)

Indexed to a common start, traffic and prices share no stable co-movement. Before 2026 the 7-day
mean of Hormuz traffic and the Brent price level are positively correlated (r = 0.48, n_eff = 42): high
prices coincided with high Gulf export volumes, as in 2022. The 2026 shock reverses the sign. A level
correlation between two trending series says little, and the effective sample size of about 40 makes this clear.

Further figures: [oil prices](results/figures/02_oil_prices.png),
[7/14/30-day trailing means](results/figures/04_rolling_averages.png),
[event windows](results/figures/09_event_studies.png).

**Event windows** (descriptive only):

| Event | Dates | Tanker traffic | Oil prices |
|---|---|---|---|
| COVID-19 shock, OPEC+ collapse | 6 Mar, 20 Apr 2020 | Hormuz transits *rose* in Q2 2020 (price-war exports) | WTI spot -36.98, Brent 9.12 |
| Suez Canal blockage | 23-29 Mar 2021 | Bab el-Mandeb tankers dipped for about 2 weeks | No lasting effect |
| Russian invasion of Ukraine | 24 Feb 2022 | No change at either chokepoint | Brent +34 % in 9 trading days |
| Red Sea attacks | from 19 Nov 2023 | Bab el-Mandeb tankers -55 % | Brent *fell* over the window |
| Israel-Iran war | 13-24 Jun 2025 | Hormuz unchanged | Brent spike and full reversal within 10 days |
| Iran war, Hormuz closure | from 28 Feb 2026 | Hormuz -94 %, still near zero in Nov 2026 | Brent 71 to 138 USD/bbl, extreme volatility since |

Only one of six disruptions, the 2026 Hormuz closure, produced both a large flow shock and a large price shock.
The 2022 price shock had no maritime footprint at these chokepoints. The 2023/24 flow shock had no price footprint.

## 5. Lead-lag and volatility analysis

Variables, all on each benchmark's trading days (same date, no publication lag, to ask whether the
information *exists*):

* flow change $f_t = \Delta \log(1 + \overline{N}^{(7)}_t)$, where $\overline{N}^{(7)}_t$ is the 7-day trailing mean of tanker transits
* oil return $r_t = P_t / P_{t-1} - 1$ (from the last strictly positive price)
* volatility $\sigma_t = \operatorname{std}(x_{t-w+1}, \dots, x_t)$ of daily changes, $w = 7$ observations
* standardized volatility $z_t = (\sigma_t - \mu_t) / s_t$, where the mean and standard deviation run over the trailing $L = 90$ observations

**Lag convention:** $\rho(k) = \operatorname{corr}(x_t, y_{t+k})$. A positive $k$ means tanker data lead oil by $k$
trading days. Ordinary 95 % bands $\pm 1.96/\sqrt{n}$ are far too narrow for persistent series. For that
reason, p-values are also reported with Bartlett's effective sample size
$n_\text{eff} = n / (1 + 2\sum_{k=1}^{30} \rho_x(k)\rho_y(k))$: about 360 instead of 1,900 for the volatility
Z-scores, and about 40 for price levels.

![Lead-lag heatmap](results/figures/08_lead_lag_heatmap.png)

| Pair | Flow change vs return: $\rho$ (p) | Vol Z vs vol Z: $\rho$ (adj. p) | Vol Z, high-GPR days | Vol Z, normal days |
|---|---|---|---|---|
| Hormuz / Brent | -0.030 (0.18) | 0.050 (0.34) | 0.299 | -0.032 |
| Hormuz / WTI | -0.028 (0.21) | 0.072 (0.18) | 0.263 | 0.017 |
| Bab el-Mandeb / Brent | 0.001 (0.97) | 0.022 (0.62) | -0.024 | 0.051 |
| Bab el-Mandeb / WTI | 0.021 (0.34) | -0.006 (0.89) | -0.035 | 0.013 |

The heatmap's red band for Hormuz volatility at positive lags (peaking at k = 26, $\rho$ = 0.16) has the same
cause as the regime result: two persistent series sharing one large episode. It is not evidence of a
26-day lead. Also see [cross-correlation detail](results/figures/07_cross_correlation.png),
[rolling correlation](results/figures/07b_rolling_correlation.png) and
[standardized volatilities](results/figures/05_volatility_zscores.png).

## 6. Strategy methodology

All strategies are long/cash on the benchmark, without leverage, and use only information available at the
close of day $t$.

| | Entry | Exit | Hypothesis |
|---|---|---|---|
| **A: Volatility crossover** | $z^\text{tanker}_t$ crosses above $z^\text{oil}_t$ | crosses below | Shipping uncertainty that oil volatility has not yet priced |
| **B: Flow momentum** | 7-day traffic mean crosses below 30-day mean | crosses back above | Falling flows signal supply loss |
| **C: Combined** | both A and B conditions hold | either fails | Both channels together |

Volatility says nothing about *direction*. Strategy A is a directional bet on a non-directional signal, and
it is tested as an exploratory hypothesis. Entries require an actual crossing: a condition that is already true
when the warm-up ends does not open a position.

**Point-in-time construction.** For a trading date $t$, maritime indicators are read at the information date
$d(t) = R(t) - 2$ days, where $R(t)$ is the most recent Tuesday on or before $t$. Two tests guard this:
one overwrites all unpublished maritime data with garbage, the other inflates all future prices, and
both assert that earlier signals stay unchanged (`tests/test_strategies.py`).

**Backtest** (vectorized, `src/backtest.py`), with $s_t$ the signal at the close of $t$ and $d = 1$ the execution delay:

$$
\begin{aligned}
p_t &= s_{t-d} \\
c_t &= \lvert p_t - p_{t-1} \rvert \cdot 5\,\text{bp} \\
r^\text{net}_t &= p_t r_t + (1 - \lvert p_t \rvert)\, r^\text{cash} - c_t \\
E_t &= 10{,}000 \prod_{s \le t} (1 + r^\text{net}_s)
\end{aligned}
$$

A delay of $d = 0$ is rejected. All strategies and benchmarks share one evaluation window, which starts after
the longest warm-up (2019-05-21). Splits are fixed in advance: development 2019 to 2022, validation 2023 to 2024,
holdout 2025 to 2026. Parameters are set in [`config.yaml`](config.yaml) and were never tuned on the holdout.

**Metric definitions** ($P = 252$): CAGR $= (E_N/E_0)^{P/N} - 1$, Sharpe $= \bar r / s_r \sqrt{P}$ with
standard error $\sqrt{(1 + \tfrac12 SR_d^2)/N}\sqrt{P}$ (Lo, 2002), Sortino with downside deviation over all
days, maximum drawdown $\min_t(E_t/\max_{s\le t}E_s - 1)$, Calmar = CAGR / |MDD|. Win rate and profit factor
are computed over completed trades and include entry and exit costs. Undefined ratios (no trades, zero
volatility) are reported as n/a, never as 0.

## 7. Backtest results: Strait of Hormuz / Brent, 2019-05-21 to 2026-11-24

![Equity curves](results/figures/11_equity_curves.png)

| Strategy | Total return | CAGR | Ann. vol | Sharpe (SE) | Sortino | Max DD | Calmar | Trades | Win rate | Profit factor | Exposure | Turnover/yr | Costs (USD) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A: Volatility crossover | -44.8 % | -7.6 % | 28.9 % | -0.13 (0.36) | -0.18 | -77.8 % | -0.10 | 118 | 42.4 % | 0.91 | 49.1 % | 31.4 | 1,184 |
| B: Flow momentum | -63.1 % | -12.4 % | 36.8 % | -0.18 (0.36) | -0.25 | -76.3 % | -0.16 | 87 | 40.2 % | 0.87 | 49.8 % | 23.1 | 389 |
| C: Combined | -70.0 % | -14.7 % | 20.1 % | -0.69 (0.36) | -0.91 | -74.8 % | -0.20 | 95 | 37.9 % | 0.62 | 27.5 % | 25.3 | 539 |
| Buy & hold | +25.3 % | +3.0 % | 56.0 % | 0.34 (0.36) | 0.49 | -87.5 % | 0.03 | - | - | - | 100 % | 0.1 | 5 |
| Cash | 0.0 % | 0.0 % | 0.0 % | n/a | n/a | 0.0 % | n/a | - | - | - | 0 % | 0 | 0 |

Spot-price backtest: a theoretical proxy, not an executable return. The -87.5 % buy-and-hold drawdown is the
April 2020 collapse of dated Brent to 9.12 USD/bbl.

![Drawdowns](results/figures/12_drawdowns.png)

**Where the returns came from.** Strategy A earned +52 % in 2020 by being out of the market during much of the
COVID crash. It then lost 48 % in 2022. Strategy B's best trade entered on 11 March 2026 at about 91 USD/bbl and gained 54 %.
Even so, B returned +36 % in 2026 while buy-and-hold returned +50 %. [Annual returns](results/figures/13_annual_returns.png)
and [entry/exit signals](results/figures/06_crossover_signals.png) are in `results/figures/`; trade lists are in `results/tables/`.

## 8. Benchmark comparison across markets

![Cumulative returns](results/figures/10_cumulative_returns.png)

Full-period Sharpe ratio (standard error about 0.36 for every cell):

| Signal source / traded benchmark | A | B | C | Buy & hold |
|---|---|---|---|---|
| Hormuz / Brent | -0.13 | -0.18 | -0.69 | 0.34 |
| Hormuz / WTI | 0.20 | -0.20 | -0.34 | 0.37 |
| Bab el-Mandeb / Brent | 0.23 | 0.28 | 0.26 | 0.34 |
| Bab el-Mandeb / WTI | **0.46** | 0.13 | 0.41 | 0.37 |

The best cell, A on Bab el-Mandeb / WTI (+91 %, max drawdown -42 % against -86 % for buy-and-hold), is one of 12
strategy/market combinations. It lies within one standard error of buy-and-hold, and its split Sharpe ratios are
0.73, -0.08 and 0.37. This is what multiple testing produces without a real signal: it is not a finding. The
lower drawdowns of A and C come from being invested only about 50 % and about 27 % of the time.

## 9. Robustness

**Chronological splits (Hormuz / Brent, Sharpe):**

| | Development 2019-22 | Validation 2023-24 | Holdout 2025-26 |
|---|---|---|---|
| A: Volatility crossover | -0.05 | -0.39 | -0.10 |
| B: Flow momentum | -0.60 | 0.23 | 0.43 |
| C: Combined | -1.10 | -0.05 | -0.47 |
| Buy & hold | 0.39 | -0.02 | 0.47 |

**Parameter sensitivity.** The grid covers volatility windows of 5 to 30 and Z-score windows of 30 to 180,
evaluated on development and validation only:

![Parameter sensitivity](results/figures/14_parameter_sensitivity.png)

The development "hot spot" (short Z-score windows) disappears in validation. The two panels share no
structure, which is the signature of noise. Strategy C ([heatmap](results/figures/14b_parameter_sensitivity_C.png))
is negative across the whole development grid. For Strategy B, the 5/20 moving-average variant looks good in
validation (Sharpe 1.00) but only matches buy-and-hold in development (both about 0.39). No variant is consistent.

**Costs, execution delay, data availability:**

![Sensitivity](results/figures/15_cost_delay_sensitivity.png)

At 30 position changes per year, costs matter. At 50 bp per change, Strategy A's Sharpe falls to -0.61.
Execution delays of 2 to 10 days move the Sharpe ratios by up to about 0.4, roughly one standard error, in no
consistent direction. None of the strategies becomes convincingly positive. The data-availability
panel is the most informative: Strategy B ranges from 0.60 (one-day lag) to -0.18 (weekly release). Any
momentum value in the flow data decays within days, faster than the data are published.

**Further checks** (tables in `results/tables/`): a long/short variant is worse than long/cash in 6 of 9
strategy/split cells, and the three improvements are small (at most +0.13 Sharpe). Strategy returns conditioned on the GPR regime are negative in high-risk regimes for all
three strategies. Brent and WTI, and Hormuz and Bab el-Mandeb, are each evaluated separately (section 8).

## 10. Limitations

* **Spot prices are not tradable.** FRED spot assessments ignore futures roll yield, contango (extreme in 2020) and
  execution. The ETF-based investable backtest is implemented but could not be run without a licensed price source.
* **Proxy variable.** Counts mix crude, product and chemical tankers and have no direction, and a VLCC counts the same
  as a small product tanker. The tonnage estimate (`traffic.measure: capacity_tanker`) is available but modelled.
* **AIS quality.** Ships can switch off transponders ("dark" transits, common for sanctioned Iranian cargo), and GPS
  jamming in the Gulf affects positions. A drop in recorded transits can therefore partly reflect behaviour rather than flows.
* **Not point-in-time.** The data are the current vintage, and the publication schedule is assumed.
* **One dominant event.** Much of the Hormuz-related statistical signal comes from a single episode (2026), and
  six events are far too few for statistical inference about event responses.
* **Short sample.** About 7.5 years of daily data give a Sharpe standard error of about 0.36, so small true edges
  cannot be distinguished from zero.

## 11. Reproduce

Python 3.11 or newer on macOS, Windows or Linux. No API keys are needed.

```bash
pip install -r requirements.txt
```

```bash
python run_research.py
```

The pipeline downloads the data on the first run, then writes the figures to `results/figures/` (PNG and SVG),
the tables to `results/tables/` (CSV) and `results/research_summary.md`. Use `python run_research.py --refresh`
to re-download.

```bash
python explore_weekly.py
```

This builds the weekly data foundation (log-change charts, scatter plots, data checks).

```bash
streamlit run app.py
```

The dashboard has five pages: weekly data foundation, market overview, volatility and correlation, strategy backtest and robustness.
Every calculation calls the same `src/` functions as the pipeline.

```bash
pytest
```

The suite has 48 tests on small, hand-checkable datasets. They cover rolling volatility, Z-scores, crossings,
position shifting, look-ahead guards, costs, equity, drawdown, Sharpe, missing data, zero and negative prices,
and the no-trade case. They need no network access, and a GitHub Actions workflow is configured to run them on
Linux, macOS and Windows with Python 3.11 and 3.13.

The notebooks in `notebooks/` walk through the same analysis step by step.

## 12. Repository structure

```
maritime-flow-alpha/
├── config.yaml              every parameter, split and event date
├── run_research.py          end-to-end pipeline
├── explore_weekly.py        weekly data foundation: log changes, scatter plots, checks
├── app.py                   Streamlit dashboard (presentation only)
├── src/
│   ├── data_loader.py       downloads, caching, metadata, manual fallback
│   ├── preprocessing.py     cleaning, two-clock alignment, publication lag, safe returns
│   ├── indicators.py        trailing means, rolling volatility, Z-scores, crossings
│   ├── correlation.py       Pearson/Spearman, rolling and lagged correlation, effective n
│   ├── strategies.py        signal rules A, B, C
│   ├── backtest.py          vectorized engine, trade extraction
│   ├── metrics.py           performance metrics
│   ├── weekly.py            weekly aggregation, log changes, robust scaling, data checks
│   ├── robustness.py        splits, grids, sensitivities, regime analysis
│   └── visualization.py     matplotlib figures
├── tests/                   pytest suite
├── notebooks/               01 exploratory, 02 volatility and correlation, 03 backtesting
├── data/README.md           sources, schema, licences, limitations
└── results/                 figures, tables, research_summary.md (generated)
```

## 13. Future research

* **Direction-aware and vessel-level flows.** Separate laden outbound VLCC/Suezmax transits from ballast traffic,
  for example with Kpler or Vortexa data or raw AIS draught changes.
* **Futures instead of spot.** Front-month and calendar spreads (Brent M1-M3) should react to supply shocks through
  backwardation, which may be a better target than outright price.
* **Freight and spreads.** For Bab el-Mandeb, tanker freight rates and Brent-Dubai spreads are the more natural
  targets than crude levels.
* **Faster data.** The data-availability test shows that any information decays within days. Real-time AIS would be
  needed to test whether it exists at all before prices adjust.
* **Point-in-time vintages.** Archive weekly PortWatch snapshots to measure revisions.

## 14. References

* Arslanalp, S., Koepke, R. and Verschuur, J. (2021). *Tracking Trade from Space: An Application to Pacific Island Countries.* IMF Working Paper 2021/225.
* Caldara, D. and Iacoviello, M. (2022). Measuring Geopolitical Risk. *American Economic Review*, 112(4), 1194-1225.
* Lo, A. W. (2002). The Statistics of Sharpe Ratios. *Financial Analysts Journal*, 58(4), 36-52.
* Bartlett, M. S. (1946). On the theoretical specification and sampling properties of autocorrelated time-series. *Supplement to the JRSS*, 8(1), 27-41.
* IMF PortWatch: <https://portwatch.imf.org/>. Sources: UN Global Platform; IMF PortWatch.
* U.S. EIA via FRED: [DCOILBRENTEU](https://fred.stlouisfed.org/series/DCOILBRENTEU), [DCOILWTICO](https://fred.stlouisfed.org/series/DCOILWTICO).
* Event context for 2026: [Council on Foreign Relations conflict tracker](https://www.cfr.org/global-conflict-tracker/conflict/confrontation-between-united-states-and-iran), [Windward maritime intelligence, 2 March 2026](https://windward.ai/blog/march-2-iran-war-maritime-intelligence-daily/), [CSIS, The Strait of Hormuz in 8 Charts](https://www.csis.org/analysis/strait-hormuz-8-charts).
