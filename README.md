# Tanker Flows and Oil Prices

Does tanker traffic through the Strait of Hormuz and Bab el-Mandeb carry tradable information about crude oil prices?

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)

The repository tests this with daily AIS-based transit counts from IMF PortWatch (2019 to November 2026), Brent and
WTI spot prices from FRED, and three rule-based strategies. Every backtest models the publication lag of the data,
charges transaction costs and uses a chronological train/validation/holdout split.

The answer is no, at least not at a daily horizon. Tanker flows show the large supply shocks clearly, including the
near-closure of Hormuz in 2026, but daily changes in flows do not lead oil returns. On the primary market pair no
strategy beats buy-and-hold, either over the full period or in the 2025-26 holdout. The only strategy that won in
validation lost heavily in development, and the one attractive parameter region in sample fails in validation. The
data are useful for monitoring supply disruptions; in this sample they did not make daily prices predictable.

![Hormuz 2026](results/figures/00_hormuz_2026_disruption.png)

*Strait of Hormuz tanker transits (top) and Brent/WTI spot prices (bottom), September 2025 to November 2026.
Transits fell from 37 per day (January to February 2026) to 2.3 per day from 1 March 2026, after the US-Israeli
strikes on Iran on 28 February. Brent rose from 71 to 138 USD/bbl by 7 April.*

## 1. Findings

All numbers come from `python run_research.py`; the full output is in
[`results/research_summary.md`](results/research_summary.md). "Sharpe" is the annualized Sharpe ratio of daily net
returns. Results on spot prices are theoretical.

1. The flow data show supply shocks clearly. Tanker transits through Bab el-Mandeb roughly halved, from about 26 to
   about 11 per day, after the Red Sea attacks began (Q4 2023 to Q1 2024), and they have not recovered. Hormuz
   transits fell by about 94 % in March 2026 and stayed near zero through November 2026.
2. Flow changes do not lead returns. The correlation between daily changes in tanker traffic (7-day smoothed) and
   oil returns lies between -0.03 and +0.02 for all four chokepoint/benchmark pairs, and the largest lagged
   correlation is -0.08. For Hormuz, 4 to 5 of 30 positive lags exceed the naive 95 % band over the full sample
   (1.5 would be expected by chance), but only 1 of 30 before 2026. No lag is consistent across pairs or samples.
3. Tanker and oil volatility move together only in high-risk regimes, and mostly because of 2026. Over the full
   sample, the correlation of standardized Hormuz tanker volatility with Brent volatility is 0.05 (p = 0.34 after
   adjusting for autocorrelation). On days with elevated geopolitical risk (GPR index) it rises to 0.30 (adjusted
   p = 0.006); without 2026 it falls to 0.16 (adjusted p = 0.11). Bab el-Mandeb shows no such effect.
4. The strategies do not beat buy-and-hold on the primary pair, Hormuz / Brent. Their full-period Sharpe ratios are
   -0.13 (A), -0.18 (B) and -0.69 (C), against 0.34 for buy-and-hold, and each estimate has a standard error of
   about 0.36. Across all 4 pairs and 3 splits, a strategy beats buy-and-hold on Sharpe in only 13 of 36 cells.
5. The best in-sample result is overfit. In the development period, Strategy A with a 7-day volatility window and a
   30-day Z-score window reaches a Sharpe of 1.24; the same cell scores -0.09 in validation. The default parameters
   were fixed before testing and were not changed after seeing this grid.
6. Publication timing decides the result. Strategy B (flow momentum) has a Sharpe of 0.60 if PortWatch data were
   available one day after the transit, and -0.18 under the realistic weekly release. In March 2026 the market
   priced the Hormuz closure before the data could be used: Brent rose 8 % on the first trading day after the
   strikes. With the weekly release, the earliest signal that could use data from after the closure was generated
   on Tuesday 3 March 2026 (data through Sunday 1 March); the first release that moved the momentum signal came out
   on 10 March, at a price of 90 USD/bbl.
7. Brent reacted more strongly than WTI to the Hormuz disruption. The Brent-WTI spread averaged 4.4 USD/bbl in 2019
   to 2025 and 14.6 USD/bbl in March and April 2026. From 27 February to 7 April 2026 Brent gained 94 % and WTI
   71 %, which fits Brent's role as the seaborne benchmark. The statistical relationships with tanker flows are
   almost identical for the two benchmarks.

## 2. Motivation: two chokepoints, two mechanisms

| | Strait of Hormuz | Bab el-Mandeb / Gulf of Aden |
|---|---|---|
| Role | Only sea exit of the Persian Gulf: Saudi, Iraqi, Emirati, Kuwaiti, Qatari and Iranian exports | Southern gate of the Red Sea and the Suez route between Asia/Middle East and Europe |
| Disruption channel | Supply: barrels cannot leave the Gulf | Logistics: rerouting around the Cape of Good Hope adds 10-14 days, freight and insurance cost |
| Expected price effect | Level shock to crude, strongest for the seaborne benchmark (Brent) | Mainly spreads, freight and delivery timing; small level effect |
| Mean tanker transits/day (2019-2026) | 46 | 17 |

Two hypotheses are tested: falling tanker traffic signals a supply shortfall, which would be bullish for crude, and
unusually volatile traffic signals uncertainty that oil volatility has not yet priced. Neither is an established
fact.

## 3. Data

| Dataset | Source | Frequency | Coverage |
|---|---|---|---|
| Tanker transit calls and estimated tanker tonnage | [IMF PortWatch](https://portwatch.imf.org/) (UN Global Platform AIS), [dataset page](https://portwatch.imf.org/datasets/3da2b9ca97684916b75c4013f95d18ab/about) | calendar day, UTC | 2019-01-01 to 2026-11-22 |
| Brent spot (DCOILBRENTEU) | [FRED / U.S. EIA](https://fred.stlouisfed.org/series/DCOILBRENTEU) | trading day | 2019-01-02 to 2026-11-24 |
| WTI spot (DCOILWTICO) | [FRED / U.S. EIA](https://fred.stlouisfed.org/series/DCOILWTICO) | trading day | 2019-01-02 to 2026-11-24 |
| Daily Geopolitical Risk index | [Caldara and Iacoviello](https://www.matteoiacoviello.com/gpr.htm) | calendar day | 2019 to 2026-11-23 |

The pipeline downloads everything automatically and caches it in `data/raw/` with a metadata sidecar; the data are
never committed. [`data/README.md`](data/README.md) documents the verified schema, the licences and manual
fallbacks. Some properties of the data matter for the results:

* PortWatch's tanker class covers crude, product and chemical tankers. No crude-only series exists, so the counts
  are a proxy for crude flows. The tonnage field is a modelled payload estimate (deadweight tonnage x estimated
  utilization) and not reported cargo. PortWatch publishes no transit direction, so inbound and outbound Gulf
  traffic cannot be separated.
* Maritime data are calendar-daily and prices are trading-daily, with different holidays for Brent and WTI. The
  maritime indicators are computed on the calendar grid and sampled on each benchmark's trading days.
* PortWatch updates weekly. At retrieval (a Wednesday) the latest observation was the previous Sunday. The default
  model lets a Tuesday release carry data through Sunday. The exact historical schedule is an assumption, so it is
  stress-tested. AIS data can be revised and only the current vintage is available, so the results are not
  verified point-in-time.
* On 20 April 2020 WTI spot printed -36.98 USD/bbl. A percentage return through a non-positive price is undefined,
  so that day is flagged and excluded. The next positive price is measured against the last positive one (-51 % on
  21 April), so the crash still counts.
* No synthetic data are used for returns. An optional backtest on investable oil ETFs (BNO, USO) is implemented but
  was not run: the only free source tried, Yahoo Finance, rate-limited the requests (HTTP 429), and its terms
  restrict redistribution. Place a CSV in `data/raw/` to run it (see `data/README.md`).

## 4. Exploratory analysis

![Tanker traffic](results/figures/01_tanker_traffic.png)

Hormuz traffic is seasonal, drifts upward from 2020 to 2023 and then collapses in 2026. Bab el-Mandeb has a regime
break in December 2023 to January 2024. Oil prices show no trace of that break (Red Sea panel below), which fits a
logistics shock better than a supply shock. The quarterly means show both breaks without any model: Bab el-Mandeb
falls from 26.1 tanker transits per day in Q4 2023 to 12.8 in Q1 2024, Hormuz from 39.4 in Q4 2025 to 3.3 in Q2
2026 ([quarterly means](results/tables/quarterly_tanker_transits.csv),
[summary statistics](results/tables/traffic_summary_statistics.csv)).

![Normalized](results/figures/03_normalized_comparison.png)

Indexed to a common start, traffic and prices share no stable co-movement. Before 2026 the 7-day mean of Hormuz
traffic and the Brent price level are positively correlated (r = 0.48, n_eff = 42), because high prices coincided
with high Gulf export volumes, as in 2022. The 2026 shock reverses the sign. A correlation between two trending
levels says little, and an effective sample size of about 40 shows how little.

Further figures: [oil prices](results/figures/02_oil_prices.png),
[7/14/30-day trailing means](results/figures/04_rolling_averages.png),
[event windows](results/figures/09_event_studies.png).

Event windows, for description only:

| Event | Dates | Tanker traffic | Oil prices |
|---|---|---|---|
| COVID-19 shock, OPEC+ collapse | 6 Mar, 20 Apr 2020 | Hormuz transits rose in Q2 2020 (price-war exports) | WTI spot -36.98, Brent 9.12 |
| Suez Canal blockage | 23-29 Mar 2021 | Bab el-Mandeb tankers dipped for about 2 weeks | No lasting effect |
| Russian invasion of Ukraine | 24 Feb 2022 | No change at either chokepoint | Brent +34 % to its peak within 9 trading days |
| Red Sea attacks | from 19 Nov 2023 | Bab el-Mandeb tankers -55 % | Brent fell over the window |
| Israel-Iran war | 13-24 Jun 2025 | Hormuz unchanged | Brent spike and full reversal within 10 days |
| Iran war, Hormuz closure | from 28 Feb 2026 | Hormuz -94 %, still near zero in Nov 2026 | Brent 71 to 138 USD/bbl, extreme volatility since |

Only one of the six disruptions, the Hormuz closure of 2026, produced both a large flow shock and a large price
shock. The price shock of 2022 left no trace at these chokepoints, and the flow shock of 2023/24 left no trace in
prices.

## 5. Lead-lag and volatility analysis

All variables are measured on each benchmark's trading days, on the same date and without publication lag, to ask
whether the information exists at all:

* flow change $f_t = \Delta \log(1 + \overline{N}^{(7)}_t)$, where $\overline{N}^{(7)}_t$ is the 7-day trailing mean of tanker transits
* oil return $r_t = P_t / P_{t-1} - 1$ (from the last strictly positive price)
* volatility $\sigma_t = \operatorname{std}(x_{t-w+1}, \dots, x_t)$ of daily changes, $w = 7$ observations
* standardized volatility $z_t = (\sigma_t - \mu_t) / s_t$, where the mean and standard deviation run over the trailing $L = 90$ observations

The lag convention is $\rho(k) = \operatorname{corr}(x_t, y_{t+k})$, so a positive $k$ means tanker data lead oil by
$k$ trading days. Ordinary 95 % bands $\pm 1.96/\sqrt{n}$ are far too narrow for persistent series, so p-values are
also reported with Bartlett's effective sample size
$n_\text{eff} = n / (1 + 2\sum_{k=1}^{30} \rho_x(k)\rho_y(k))$. It is about 360 instead of 1,900 for the volatility
Z-scores, and about 40 for price levels. A day counts as high-risk when the 30-day mean of the daily
Caldara-Iacoviello GPR index is above its own 75th percentile over the trailing year, which uses only past data.

![Lead-lag heatmap](results/figures/08_lead_lag_heatmap.png)

| Pair | Flow change vs return: $\rho$ (p) | Vol Z vs vol Z: $\rho$ (adj. p) | Vol Z, high-GPR days | Vol Z, normal days |
|---|---|---|---|---|
| Hormuz / Brent | -0.030 (0.18) | 0.050 (0.34) | 0.299 | -0.032 |
| Hormuz / WTI | -0.028 (0.21) | 0.072 (0.18) | 0.263 | 0.017 |
| Bab el-Mandeb / Brent | 0.001 (0.97) | 0.022 (0.62) | -0.024 | 0.051 |
| Bab el-Mandeb / WTI | 0.021 (0.34) | -0.006 (0.89) | -0.035 | 0.013 |

The red band in the heatmap for Hormuz volatility at positive lags (peak at k = 26, $\rho$ = 0.16) has the same
cause as the regime result: two persistent series that share one large episode. It is no evidence of a 26-day
lead. See also the [cross-correlation detail](results/figures/07_cross_correlation.png), the
[rolling correlation](results/figures/07b_rolling_correlation.png) and the
[standardized volatilities](results/figures/05_volatility_zscores.png).

## 6. Strategy methodology

All strategies are long or in cash on the benchmark, without leverage, and use only information available at the
close of day $t$.

| | Entry | Exit | Hypothesis |
|---|---|---|---|
| A: Volatility crossover | $z^\text{tanker}_t$ crosses above $z^\text{oil}_t$ | crosses below | Shipping uncertainty that oil volatility has not yet priced |
| B: Flow momentum | 7-day traffic mean crosses below 30-day mean | crosses back above | Falling flows signal supply loss |
| C: Combined | both A and B conditions hold | either fails | Both channels together |

Volatility says nothing about direction, so Strategy A is a directional bet on a non-directional signal and is
tested as an exploratory hypothesis. Entries require an actual crossing; a condition that is already true when the
warm-up ends does not open a position.

For a trading date $t$, the maritime indicators are read at the information date $d(t) = R(t) - 2$ days, where
$R(t)$ is the most recent Tuesday on or before $t$. Two tests guard this point-in-time construction. One overwrites
all unpublished maritime data with garbage, the other inflates all future prices, and both assert that earlier
signals stay unchanged (`tests/test_strategies.py`).

The backtest is vectorized (`src/backtest.py`). With $s_t$ the signal at the close of $t$ and $d = 1$ the execution
delay:

$$
\begin{aligned}
p_t &= s_{t-d} \\
c_t &= \lvert p_t - p_{t-1} \rvert \cdot 5\,\text{bp} \\
r^\text{net}_t &= p_t r_t + (1 - \lvert p_t \rvert)\, r^\text{cash} - c_t \\
E_t &= 10{,}000 \prod_{s \le t} (1 + r^\text{net}_s)
\end{aligned}
$$

A delay of $d = 0$ is rejected. All strategies and benchmarks share one evaluation window, which starts after the
longest warm-up (2019-05-21). The splits were fixed in advance: development 2019 to 2022, validation 2023 to 2024,
holdout 2025 to 2026. Parameters are set in [`config.yaml`](config.yaml) and were never tuned on the holdout.

Metrics use $P = 252$: CAGR $= (E_N/E_0)^{P/N} - 1$, Sharpe $= \bar r / s_r \sqrt{P}$ with standard error
$\sqrt{(1 + \tfrac12 SR_d^2)/N}\sqrt{P}$ (Lo, 2002), Sortino with downside deviation over all days, maximum drawdown
$\min_t(E_t/\max_{s\le t}E_s - 1)$, and Calmar = CAGR / |MDD|. Win rate and profit factor are computed over
completed trades and include entry and exit costs. Undefined ratios (no trades, zero volatility) are reported as
n/a, never as 0.

## 7. Backtest results: Strait of Hormuz / Brent, 2019-05-21 to 2026-11-24

![Equity curves](results/figures/11_equity_curves.png)

| Strategy | Total return | CAGR | Ann. vol | Sharpe (SE) | Sortino | Max DD | Calmar | Trades | Win rate | Profit factor | Exposure | Turnover/yr | Costs (USD) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A: Volatility crossover | -44.8 % | -7.6 % | 28.9 % | -0.13 (0.36) | -0.18 | -77.8 % | -0.10 | 118 | 42.4 % | 0.91 | 49.1 % | 31.4 | 1,184 |
| B: Flow momentum | -63.1 % | -12.4 % | 36.8 % | -0.18 (0.36) | -0.25 | -76.3 % | -0.16 | 87 | 40.2 % | 0.87 | 49.8 % | 23.1 | 389 |
| C: Combined | -70.0 % | -14.7 % | 20.1 % | -0.69 (0.36) | -0.91 | -74.8 % | -0.20 | 95 | 37.9 % | 0.62 | 27.5 % | 25.3 | 539 |
| Buy & hold | +25.3 % | +3.0 % | 56.0 % | 0.34 (0.36) | 0.49 | -87.5 % | 0.03 | - | - | - | 100 % | 0.1 | 5 |
| Cash | 0.0 % | 0.0 % | 0.0 % | n/a | n/a | 0.0 % | n/a | - | - | - | 0 % | 0 | 0 |

This is a backtest on spot prices, a theoretical proxy and not an executable return. The buy-and-hold drawdown of
-87.5 % is the collapse of dated Brent to 9.12 USD/bbl in April 2020.

![Drawdowns](results/figures/12_drawdowns.png)

Strategy A earned +52 % in 2020 by staying out of the market for much of the COVID crash, then lost 48 % in 2022.
Strategy B's best trade entered on 11 March 2026 at about 91 USD/bbl and gained 54 %; even so, B returned +36 % in
2026 while buy-and-hold returned +50 %. [Annual returns](results/figures/13_annual_returns.png) and
[entry/exit signals](results/figures/06_crossover_signals.png) are in `results/figures/`, and the trade lists are in
`results/tables/`.

## 8. Benchmark comparison across markets

![Cumulative returns](results/figures/10_cumulative_returns.png)

Full-period Sharpe ratios (the standard error is about 0.36 for every cell):

| Signal source / traded benchmark | A | B | C | Buy & hold |
|---|---|---|---|---|
| Hormuz / Brent | -0.13 | -0.18 | -0.69 | 0.34 |
| Hormuz / WTI | 0.20 | -0.20 | -0.34 | 0.37 |
| Bab el-Mandeb / Brent | 0.23 | 0.28 | 0.26 | 0.34 |
| Bab el-Mandeb / WTI | 0.46 | 0.13 | 0.41 | 0.37 |

The best cell, A on Bab el-Mandeb / WTI (+91 %, maximum drawdown -42 % against -86 % for buy-and-hold), is one of 12
strategy/market combinations. It lies within one standard error of buy-and-hold, and its Sharpe ratios by split are
0.73, -0.08 and 0.37. With 12 combinations and no real signal, one of them is expected to look this good by chance.
The smaller drawdowns of A and C come from being invested only about 50 % and 27 % of the time.

## 9. Robustness

Chronological splits for Hormuz / Brent (Sharpe):

| | Development 2019-22 | Validation 2023-24 | Holdout 2025-26 |
|---|---|---|---|
| A: Volatility crossover | -0.05 | -0.39 | -0.10 |
| B: Flow momentum | -0.60 | 0.23 | 0.43 |
| C: Combined | -1.10 | -0.05 | -0.47 |
| Buy & hold | 0.39 | -0.02 | 0.47 |

The parameter grid covers volatility windows of 5 to 30 and Z-score windows of 30 to 180, evaluated on development
and validation only:

![Parameter sensitivity](results/figures/14_parameter_sensitivity.png)

The development hot spot at short Z-score windows disappears in validation, and the two panels share no structure,
as expected from noise. Strategy C ([heatmap](results/figures/14b_parameter_sensitivity_C.png)) is negative across
the whole development grid. For Strategy B, the 5/20 moving-average variant looks good in validation (Sharpe 1.00)
but only matches buy-and-hold in development (both about 0.39). No variant is consistent.

Costs, execution delay and data availability:

![Sensitivity](results/figures/15_cost_delay_sensitivity.png)

At 30 position changes per year, costs matter: at 50 bp per change, Strategy A's Sharpe falls to -0.61. Execution
delays of 2 to 10 days move the Sharpe ratios by up to about 0.4, roughly one standard error, in no consistent
direction, and none of the strategies becomes convincingly positive. The data-availability panel tells the most:
Strategy B ranges from 0.60 with a one-day lag to -0.18 with the weekly release. Whatever momentum the flow data
contain decays within days, faster than the data are published.

Further checks, with tables in `results/tables/`: a long/short variant is worse than long/cash in 6 of 9
strategy/split cells, and the three improvements are small (at most +0.13 Sharpe). Conditioned on the GPR regime,
the returns of all three strategies are negative in high-risk regimes. Brent and WTI, and Hormuz and Bab el-Mandeb,
are each evaluated separately (section 8).

## 10. Limitations

* Spot prices are not tradable. FRED spot assessments ignore the futures roll yield, contango (extreme in 2020) and
  execution. The ETF-based investable backtest is implemented but could not be run without a licensed price source.
* The counts are a proxy. They mix crude, product and chemical tankers, have no direction, and a VLCC counts the
  same as a small product tanker. The tonnage estimate (`traffic.measure: capacity_tanker`) is available but
  modelled.
* AIS quality is limited. Ships can switch off their transponders ("dark" transits, common for sanctioned Iranian
  cargo), and GPS jamming in the Gulf affects positions, so a drop in recorded transits can partly reflect behaviour
  and not flows.
* The data are not point-in-time: they are the current vintage, and the publication schedule is assumed.
* One event dominates. Much of the Hormuz-related statistical signal comes from a single episode (2026), and six
  events are far too few for statistical inference about event responses.
* The sample is short. About 7.5 years of daily data give a Sharpe standard error of about 0.36, so small true edges
  cannot be distinguished from zero.

## 11. Reproduce

You need Python 3.11 or newer on macOS, Windows or Linux; no API keys are needed.

```bash
pip install -r requirements.txt
```

```bash
python run_research.py
```

The pipeline downloads the data on the first run and writes the figures to `results/figures/` (PNG and SVG), the
tables to `results/tables/` (CSV) and the summary to `results/research_summary.md`. Use
`python run_research.py --refresh` to download again.

```bash
streamlit run app.py
```

The dashboard has four pages: market overview, volatility and correlation, strategy backtest and robustness. Every
calculation calls the same `src/` functions as the pipeline.

```bash
pytest
```

The 42 tests run on small datasets that can be checked by hand. They cover rolling volatility, Z-scores, crossings,
position shifting, look-ahead guards, costs, equity, drawdown, Sharpe, missing data, zero and negative prices, and
the case without trades. They need no network access, and a GitHub Actions workflow runs them on Linux, macOS and
Windows with Python 3.11 and 3.13.

## 12. Repository structure

```
tanker-flows-oil-prices/
├── config.yaml              every parameter, split and event date
├── run_research.py          end-to-end pipeline
├── app.py                   Streamlit dashboard (presentation only)
├── src/
│   ├── data_loader.py       downloads, caching, metadata, manual fallback
│   ├── preprocessing.py     cleaning, two-clock alignment, publication lag, safe returns
│   ├── indicators.py        trailing means, rolling volatility, Z-scores, crossings
│   ├── correlation.py       Pearson/Spearman, rolling and lagged correlation, effective n
│   ├── strategies.py        signal rules A, B, C
│   ├── backtest.py          vectorized engine, trade extraction
│   ├── metrics.py           performance metrics
│   ├── robustness.py        splits, grids, sensitivities, regime analysis
│   └── visualization.py     matplotlib figures
├── tests/                   pytest suite
├── data/README.md           sources, schema, licences, limitations
└── results/                 figures, tables, research_summary.md (generated)
```

## 13. Possible extensions

* Direction-aware, vessel-level flows: separate laden outbound VLCC and Suezmax transits from ballast traffic, for
  example with Kpler or Vortexa data or raw AIS draught changes.
* Futures instead of spot: front-month prices and calendar spreads (Brent M1-M3) should react to supply shocks
  through backwardation and may be a better target than the outright price.
* Freight and spreads: for Bab el-Mandeb, tanker freight rates and Brent-Dubai spreads are more natural targets than
  crude levels.
* Faster data: the data-availability test shows that any information decays within days, so real-time AIS would be
  needed to test whether it exists before prices adjust.
* Point-in-time vintages: archive the weekly PortWatch snapshots to measure revisions.

## 14. References

* Arslanalp, S., Koepke, R. and Verschuur, J. (2021). *Tracking Trade from Space: An Application to Pacific Island Countries.* IMF Working Paper 2021/225.
* Bartlett, M. S. (1946). On the theoretical specification and sampling properties of autocorrelated time-series. *Supplement to the JRSS*, 8(1), 27-41.
* Caldara, D. and Iacoviello, M. (2022). Measuring Geopolitical Risk. *American Economic Review*, 112(4), 1194-1225.
* Lo, A. W. (2002). The Statistics of Sharpe Ratios. *Financial Analysts Journal*, 58(4), 36-52.
* IMF PortWatch: <https://portwatch.imf.org/>. Sources: UN Global Platform; IMF PortWatch.
* U.S. EIA via FRED: [DCOILBRENTEU](https://fred.stlouisfed.org/series/DCOILBRENTEU), [DCOILWTICO](https://fred.stlouisfed.org/series/DCOILWTICO).
* Event context for 2026: [Council on Foreign Relations conflict tracker](https://www.cfr.org/global-conflict-tracker/conflict/confrontation-between-united-states-and-iran), [Windward maritime intelligence, 2 March 2026](https://windward.ai/blog/march-2-iran-war-maritime-intelligence-daily/), [CSIS, The Strait of Hormuz in 8 Charts](https://www.csis.org/analysis/strait-hormuz-8-charts).

## How this project was built

Built with AI coding assistance (Claude Code). The research questions, the design decisions and the interpretation of the results are my own. I have reviewed all of the code and the results, and I can explain every part of them.
