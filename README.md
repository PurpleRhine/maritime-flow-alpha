# Maritime Flow Alpha

**What can satellite-tracked tanker traffic through Hormuz and Bab el-Mandeb tell us about crude oil prices?**

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey) ![Tests](https://github.com/PurpleRhine/maritime-flow-alpha/actions/workflows/tests.yml/badge.svg)

This project studies daily AIS tanker transits (IMF PortWatch, 2019 to November 2026) through two oil chokepoints
and compares them with Brent and WTI. It starts with the data, building a weekly grid on which tanker counts and
oil prices are directly comparable and checking that grid for errors. Only then does it ask what the data can and cannot support.

**Findings in three sentences.** In normal times, weekly changes in tanker traffic and oil prices are unrelated;
tanker counts are about twice as volatile as the oil price and almost all of that is noise. During a genuine
supply disruption (the 2026 Hormuz closure) the two move clearly against each other. The price usually moves first,
because it reacts to news, while ships react days later and the data are published weekly. The data are therefore a good
**gauge of the physical situation** but a poor **trading signal**, and they become useful only as one layer of a
broader decision-support system (section 6).

![Hormuz 2026](results/figures/00_hormuz_2026_disruption.png)

*Daily Hormuz tanker transits and Brent/WTI, September 2025 to November 2026. Transits fell from 37 a day
(January to February 2026) to 2.3 a day from 1 March, after US-Israeli strikes on Iran on 28 February.
Brent rose from 71 to 138 USD/bbl by 7 April.*

**Contents:** [1 Question](#1-question) · [2 Data foundation](#2-data-foundation) ·
[3 What the data show](#3-what-the-data-show) · [4 Results with little information](#4-results-that-look-interesting-but-carry-little-information) ·
[5 Conclusions](#5-conclusions) · [6 Decision-support system](#6-from-research-to-a-decision-support-system) ·
[7 Method choices](#7-method-choices-and-why) · [8 Limitations](#8-limitations) · [9 Reproduce](#9-reproduce)

---

## 1. Question

| | Strait of Hormuz | Bab el-Mandeb / Gulf of Aden |
|---|---|---|
| Role | Only sea exit of the Persian Gulf (Saudi, Iraqi, Emirati, Kuwaiti, Qatari, Iranian exports) | Southern gate of the Red Sea and the Suez route |
| Disruption channel | **Supply:** barrels cannot leave the Gulf | **Logistics:** rerouting around Africa adds time, freight and insurance cost |
| Tanker transits, 2019-2026 average | 46 per day | 17 per day |

Hypotheses (treated as hypotheses, not facts): falling tanker traffic signals lost supply and higher prices.
Tanker data may lead prices. Brent, the seaborne benchmark, should react more than WTI.

## 2. Data foundation

| Data | Source | Frequency | Coverage |
|---|---|---|---|
| Tanker transits and estimated tonnage | [IMF PortWatch](https://portwatch.imf.org/) (UN Global Platform AIS), [dataset](https://portwatch.imf.org/datasets/3da2b9ca97684916b75c4013f95d18ab/about) | calendar day (UTC) | 2019-01-01 to 2026-11-22 |
| Brent spot, WTI spot | [FRED / U.S. EIA](https://fred.stlouisfed.org/series/DCOILBRENTEU), [WTI](https://fred.stlouisfed.org/series/DCOILWTICO) | trading day | 2019 to 2026-11-24 |
| Geopolitical risk index | [Caldara and Iacoviello](https://www.matteoiacoviello.com/gpr.htm) | calendar day | 2019 to 2026-11-23 |

All data are downloaded automatically and cached. [`data/README.md`](data/README.md) documents the verified schema,
licences and the manual fallback for each source.

**Data provenance.** All series are real observations downloaded from the original sources. Nothing is
synthetic or simulated. The analysis in this repository uses the following vintage:

| Raw file | Retrieved (UTC) | Coverage | SHA-256 (first 16 characters) |
|---|---|---|---|
| `portwatch_chokepoints.csv` | 2026-11-25 21:13 | 2019-01-01 to 2026-11-22 | `58b89e4b955fd834` |
| `fred_DCOILBRENTEU.csv` | 2026-11-25 21:15 | to 2026-11-24 | `dd47c124a88765a6` |
| `fred_DCOILWTICO.csv` | 2026-11-25 21:15 | to 2026-11-24 | `44e1fa56d9583b71` |
| `gpr_daily.xls` | 2026-11-25 21:19 | to 2026-11-23 | `65e2da878d91ecd8` |

Full checksums, source URLs and row counts are in [`results/tables/data_sources.csv`](results/tables/data_sources.csv).
Raw files are not committed (licence terms), but the derived weekly panels are
([`results/tables/weekly/`](results/tables/weekly/)), so every weekly number can be checked without downloading.
`python run_research.py --refresh` downloads the data again from the original sources. A new download will have a
different checksum, because PortWatch adds new weeks and may revise history.

**What the tanker data are, and are not.** PortWatch counts every tanker crossing the chokepoint boundary
(crude, product and chemical tankers together). It does **not** publish transit direction or whether a ship
is laden, so a count is a *proxy* for oil flows, not a barrel measure. A supertanker (about 2 million barrels) counts the
same as a small product tanker.

**The weekly grid.** Both series are put on the same Saturday-to-Friday week. Tanker traffic is the sum of
the 7 daily counts. Oil is the last close of the week, normally Friday, so the Friday-to-Friday price change
covers exactly the same 7 days. Both are then expressed as **weekly log changes**,
$\Delta \log x_t = \log(x_t / x_{t-1})$. These are unit-free, so counts and USD prices share one axis.

**Checks run on the weekly panel** ([`results/weekly_data_check.md`](results/weekly_data_check.md)):

* 411 complete weeks. The incomplete first and last weeks are dropped, and there are no gaps in the daily tanker data.
* 12 weeks without a Friday Brent close (holidays) use the last trading day of that week.
* No non-positive weekly closes. The negative WTI print of 20 April 2020 falls inside a week and is
  handled in the daily data (see section 7).
* 35 Hormuz weeks, all from March 2026, have fewer than 50 transits. They are flagged rather than removed,
  because at such low counts a change of a few ships moves the log change a lot.
* The 10 largest weekly tanker moves were matched against known events. For Hormuz, all 10 fall in the 2026
  crisis. For Bab el-Mandeb, 9 fall after the Red Sea traffic drop (from 2024), where lower counts make weekly
  changes noisier, and one is the rebound after the Suez blockage (April 2021). None of them is an unexplained data error.

## 3. What the data show

### 3.1 Structural breaks are visible without any model

![Tanker traffic](results/figures/01_tanker_traffic.png)

* **Bab el-Mandeb** tanker transits fall from about 26 to about 11 per day after the Red Sea attacks begin
  (late 2023) and do not recover.
* **Hormuz** collapses by about 94 % in March 2026 and stays near zero through November 2026.

The data reliably capture large physical shocks. The question is whether that information reaches prices,
and whether it does so before prices have already moved.

### 3.2 In normal times, weekly tanker changes and oil changes are unrelated

![Weekly log changes](results/figures/weekly/w2_log_changes_hormuz_brent.png)

*Top: raw weekly log changes on one scale. Bottom: each series divided by its robust standard deviation.
Grey weeks have fewer than 50 transits. Triangles mark values beyond the axis.*

![Weekly scatter](results/figures/weekly/w3_scatter_brent.png)

*One dot per week. Left: oil change in the same week. Right: oil change in the following week. A usable
relationship would appear as a tilted cloud.*

How to read these charts:

* For Hormuz in 2019 to 2025, tanker counts move about **twice as much** per week as Brent (standard deviation
  0.13 vs 0.06). The two series do not move together: the overlay shows no shared up and down
  pattern, and the scatter clouds are round.
* Across all four chokepoint/benchmark pairs, the same-week and next-week correlations lie between -0.08 and +0.05 for
  2019 to 2025. With about 360 weeks, anything inside roughly ±0.10 is indistinguishable from zero. The fitted
  slopes are all within their uncertainty of zero (p ≥ 0.14).
* **The shape of a cloud is not a trend.** The Hormuz cloud looks taller and the Bab el-Mandeb cloud wider.
  That is an axis effect: one extreme 2026 week stretches the Hormuz x-axis. The actual spreads are almost
  identical (0.13 vs 0.14). A relationship would show as a *tilt*, not as an elongation along an axis.

Interpretation: normal week-to-week variation in transit counts comes from schedules, loading cycles, weather
and AIS reception, not from supply changes that the oil market prices.

### 3.3 In the 2026 crisis, transits and price move against each other

![Crisis timeline](results/figures/weekly/w4_crisis_timeline_hormuz_brent.png)

Reading the crisis week by week:

1. **Before the strikes:** transits rise to 342 and 377 in the last two weeks of February, the highest weeks of
   2026. This is consistent with ships leaving or loading before an expected escalation.
2. **Closure:** in the week to 6 March, transits fall 88 % and Brent rises 34 %. Then come 3 transits a
   week and a peak of 127.61 USD on 3 April.
3. **Price falls while the strait stays closed:** Brent drops from 128 to 89 between April and mid-June,
   although transits stay between 5 and 37 a week. The market is pricing the ceasefire and negotiations, not ships.
4. **Partial reopening:** 95, 85 and 65 transits in the weeks to 26 June, 3 July and 10 July. Brent marks its
   trough (68.68) in exactly this window.
5. **Closed again:** 16 transits in the week to 17 July, then single digits. Brent climbs back to 135.51 by early October.
6. **Price falls again without a reopening:** in October and November Brent drops to 92.76 while transits
   stay between 1 and 10 a week.

The pattern "ships moving, price low; ships stopped, price high" is real. Points 3 and 6 show the price also
moves on information the transit counts do not contain. At the turning points, the price tends to move first.

### 3.4 The relationship changes sign between regimes

![Level regimes](results/figures/weekly/w5_level_regimes_hormuz_brent.png)

*Weekly transit level against Brent level. Grey: weeks before March 2026. Blue: crisis weeks, connected in
time order.*

* **Before the crisis**, high transit weeks coincide with *higher* prices (correlation of log levels +0.38).
  Strong demand and high Gulf exports occur together, as in 2022.
* **During the crisis**, the sign flips (-0.51): fewer ships go with higher prices.

The same variable carries the opposite meaning in two regimes. This is the main reason a single fixed
rule fitted on 2019 to 2025 cannot work in 2026, and why a system must identify the regime first.

### 3.5 A flow shock is not always a price shock

![Events](results/figures/09_event_studies.png)

| Event | Tanker traffic | Oil price |
|---|---|---|
| COVID-19, April 2020 | Hormuz transits *rose* (price-war exports) | WTI spot -36.98, Brent 9.12 |
| Russia invades Ukraine, Feb 2022 | No change at either chokepoint | Brent +34 % in 9 trading days |
| Red Sea attacks, from Nov 2023 | Bab el-Mandeb tankers -55 % | Brent *fell* over the window |
| Israel-Iran war, June 2025 | Hormuz unchanged | Short spike, fully reversed in about 10 days |
| Hormuz closure, from Feb 2026 | Hormuz -94 % | Brent 71 to 138 USD |

Only one of these five events combines a large flow shock with a large price shock. The Red Sea case is the
instructive counterexample: ships were rerouted, not lost, so supply was delayed but not removed.

### 3.6 Brent reacts more than WTI to a Gulf disruption

The Brent-WTI spread averaged 4.4 USD/bbl in 2019 to 2025 and 14.6 USD/bbl in March to April 2026. From 27
February to 7 April 2026, Brent gained 94 % and WTI 71 %. This fits Brent's role as the seaborne benchmark.
Statistically, the relationship to tanker counts is otherwise almost identical for the two benchmarks.

## 4. Results that look interesting but carry little information

The repository also contains a daily analysis and three rule-based strategies. **The strategies are exploratory
baselines.** They were not derived from a market mechanism; they test whether the patterns in the data translate
mechanically into positions. They are kept because *why* they fail is instructive. The correct conclusion is
**"no robust edge demonstrated"**, not "no edge exists".

| Result | Looks like | Why it is weak |
|---|---|---|
| Daily lead-lag heatmap ([figure](results/figures/08_lead_lag_heatmap.png)): Hormuz volatility vs Brent volatility peaks at a lag of 26 days, ρ = 0.16 | Tankers lead oil by about a month | Rolling volatilities are highly persistent: 1,900 observations carry only about 360 independent ones (Bartlett's $n_\text{eff}$). The adjusted p-value is 0.34, and the peak comes from the single 2026 episode. |
| Volatility co-movement in high geopolitical-risk weeks: 0.30 vs -0.03 (adjusted p = 0.006) | Signal works when risk is high | Falls to 0.16 (p = 0.11) without 2026. One episode, not a regularity. |
| Level correlation Hormuz vs Brent before 2026: r = 0.48 | Strong relationship | Two trending series. Only about 40 effective observations, and the sign flips in 2026 (section 3.4). |
| Bab el-Mandeb, Strategy C: Sharpe 0.96 (WTI) and 0.72 (Brent) vs buy-and-hold 0.36 / 0.34, above buy-and-hold in all three periods | A working strategy | Fragile and most likely a calendar artifact, see below. |
| Strategy A with a 5-day volatility and 30-day Z-score window: Sharpe 1.16 in 2019-2022 | Strong strategy | -0.36 in 2023-2024. A best cell picked from a 20-cell grid, i.e. overfitting ([figure](results/figures/14_parameter_sensitivity.png)). |

**Why the Bab el-Mandeb result is not trusted.** Three checks speak against a real effect:

1. **It depends on one day of execution timing.** For WTI, the Sharpe ratio is 0.41 when filling at the signal's own
   close, 0.96 at the next close (the default) and 0.31 a day later. A genuine signal derived from weekly data
   should not swing like this over a single trading day.
2. **Most position changes take effect on the same weekday.** Because the data arrive in a weekly release,
   about two thirds of position changes fall on Thursdays. The execution delay therefore decides whether each
   Wednesday's return is earned under the old or the new position. Wednesday is when the EIA publishes its
   weekly inventory report. That is a likely calendar artifact; it has not been tested separately.
3. **Fresher data make it worse.** With a one-day publication lag instead of a weekly release, the Sharpe ratio
   falls from 0.96 to 0.11. Real information should become more valuable when it arrives earlier, not less.

Across all four markets, three strategies and three periods, a strategy beats buy-and-hold on Sharpe in 19 of
36 cells. This is roughly what chance alone produces, and 14 of the 19 are Bab el-Mandeb cells, i.e. the fragile case above.

**The backtests in brief** (Hormuz signals, Brent spot, 5 bp costs, weekly data release, filled at the next close,
2019-05 to 2026-11):

| Strategy | Rule | Sharpe | Total return | Max drawdown |
|---|---|---|---|---|
| A: Volatility crossover | long while tanker volatility (Z) > oil volatility (Z) | -0.23 | -57.2 % | -77.1 % |
| B: Flow momentum | long while 7-day transits < 30-day average | 0.12 | -16.2 % | -65.9 % |
| C: Combined | A and B | -0.58 | -68.0 % | -76.6 % |
| Buy & hold | | 0.34 | +25.3 % | -87.5 % |

Each Sharpe ratio has a standard error of about 0.36.

![Equity curves](results/figures/11_equity_curves.png)

**Execution assumption.** Signals use the close of day $t$. The default fills at the close of day $t+1$
(`execution_delay: 2`), because a signal computed from a closing price cannot be traded at that same close.
Filling at the same close is reported only as an optimistic sensitivity case. Delays of 1 to 10 days are in
`results/tables/sensitivity_execution_delay.csv`.

Why the strategies fail on the primary market, in order of importance:

1. **No relationship in normal times** (section 3.2). A rule that trades every week mostly trades noise.
2. **The price moves before the data are available.** In March 2026, Brent rose 8 % on the first trading day.
   The first weekly release that moved Strategy B arrived on Tuesday 10 March and was filled on 11 March, at about 91 USD.
3. **The relationship changes sign between regimes** (section 3.4), so no fixed rule fits both.
4. **One real event.** About 7.5 years of data give a Sharpe-ratio standard error of about 0.36. A small genuine
   edge could not be distinguished from zero.
5. **Spot prices are not tradable.** A futures or ETF backtest with roll rules is the most important missing
   extension (section 8).

**Why daily and weekly numbers differ.** Daily correlations between tanker changes and oil returns are close to
zero (-0.03 to +0.02). The weekly Hormuz-Brent correlation over the full sample is more negative (-0.11, next
week -0.20). This is not a contradiction. Daily transit changes are almost pure counting noise. Weekly
aggregation averages much of it out, and the few crisis weeks with huge moves then dominate the full-sample
number. Before 2026 both frequencies give values close to zero. So a link exists only in the crisis regime, and
it becomes more visible the more of the counting noise is averaged away.

All strategy, robustness and sensitivity results are in [`results/research_summary.md`](results/research_summary.md)
and [`results/tables/`](results/tables/).

## 5. Conclusions

* **Tanker counts describe the physical state of a chokepoint well:** open, disrupted, partially reopening.
  They do so reliably and for free.
* **They do not forecast prices on their own.** Outside a disruption there is no measurable link. Inside one,
  prices react to news first, and the counts confirm what happened.
* **They help classify a shock.** A drop in flows with a strong price reaction (Hormuz 2026) is a supply shock.
  A drop without one (Red Sea 2023/24) is a logistics shock.
* **When could they add value?** Where the market is slow to observe the physical reality: gradual export
  changes, sanctioned or opaque flows, and reopenings that start before they are officially announced.
  Testing this would require daily, laden-only, direction-aware data (see below).

**What would improve the tanker signal itself:**

| Improvement | Why |
|---|---|
| Direction (outbound from the Gulf) and laden status | Separates oil leaving the Gulf from ballast traffic |
| Vessel size or cargo volume in barrels | One VLCC equals many small product tankers |
| Daily, low-latency data | A weekly release is slower than the market |
| Point-in-time vintages | AIS data are revised, and historical tests should use what was known at the time |
| More disruption episodes | One event cannot establish a rule |

## 6. From research to a decision-support system

The results argue for using tanker data as **one layer of a monitoring system** rather than as a standalone
signal. The system answers "What is happening in the oil market right now, and how confident are we?",
not "What will the price be tomorrow?"

| Layer | Question | Example data | Access | Typical delay |
|---|---|---|---|---|
| Physical flows | Is oil moving? | Chokepoint transits (this project), port calls, country exports | PortWatch free; Kpler or Vortexa paid | 1 week (free), near real time (paid) |
| Inventories | Are stocks building or drawing? | EIA weekly US stocks, Cushing; satellite tank-farm estimates | EIA free; satellite paid | 1 week |
| Price and curve | What does the market expect? | Brent and WTI, futures curve (backwardation = scarcity), Brent-WTI and Brent-Dubai spreads | exchange or broker data | real time |
| Transport cost | Is shipping disrupted? | Tanker freight rates, war-risk insurance premiums | mostly paid | daily |
| Risk and news | How tense is the situation? | GPR index, news flow | GPR free | daily |
| Positioning | How is the market positioned? | CFTC Commitments of Traders | free | weekly |

**Design principles derived from this project:**

1. **Store every value with its publication time** (point-in-time). Only data that were actually available may enter a decision.
2. **Detect the regime first** (normal vs disrupted), because the same variable means different things in each (section 3.4).
3. **Require confirmation across independent layers.** Example: falling Gulf transits, plus a widening Brent-WTI
   spread, plus steepening backwardation, suggests a supply shock. Falling transits with a calm curve suggest a logistics shock.
4. **Use robust scales for alerts** (median and median absolute deviation, as in this project's weekly charts) so one
   extreme week does not distort every threshold.
5. **Evaluate on events, not on daily returns.** Ask whether the system classified each disruption correctly and how
   early, rather than optimizing a daily trading rule on one episode.
6. **Write hypotheses down before testing.** This project's own parameter grid shows how easily a best cell can look convincing.

A first version could be built from free sources only: PortWatch, EIA inventories, FRED prices, CFTC
positioning and the GPR index.

## 7. Method choices, and why

| Choice | Reason |
|---|---|
| Weekly log changes | Unit-free, so counts and prices are comparable. Additive over time. Robust to the daily noise in counts. |
| Saturday-to-Friday weeks, Friday close | Tanker sum and price change cover the same 7 days. |
| Robust standardization (1.4826 × MAD) | The ordinary standard deviation is inflated by the 2026 crisis and would flatten every other week in the charts. |
| Fill at the next close (`execution_delay: 2`) | A signal computed from a closing price cannot be traded at that same close. |
| Weekly publication lag in backtests | PortWatch updates weekly; at retrieval (a Wednesday) the latest data were from the previous Sunday. |
| Effective sample size (Bartlett) | Persistent series give far fewer independent observations than their length suggests. Naive p-values would overstate significance. |
| Negative WTI (20 April 2020) | No percentage return is defined through a negative price. That day is excluded, and the next return is measured from the last positive price, so the crash is not skipped. |
| No machine learning | One major event and about 400 weeks do not support a flexible model. Transparent statistics make the limits visible. |

## 8. Limitations

* Transit counts mix vessel types and have no direction or laden status.
* PortWatch data are the current vintage. Revisions and the historical release schedule cannot be verified.
* Spot prices (FRED) are not directly tradable. An ETF-based backtest is implemented but was not run: no
  licensed price source was available (see [`data/README.md`](data/README.md)).
* The informative part of the sample is essentially one event (2026).
* Event dates come from contemporaneous reporting. The event charts are descriptive and are not causal evidence.

## 9. Reproduce

Python 3.11 or newer on Windows, macOS or Linux. No API keys are needed.

```bash
pip install -r requirements.txt
```

```bash
python run_research.py
```

Downloads and caches the data, then writes all daily-analysis figures, tables and `results/research_summary.md`.

```bash
python explore_weekly.py
```

Builds the weekly data foundation and the charts in sections 2 and 3.

```bash
streamlit run app.py
```

Interactive dashboard. The first page, *Weekly data foundation*, shows the weekly overlay with zoom, series toggles and a
lag selector for the scatter.

```bash
pytest
```

49 tests on small, hand-checkable datasets, run by GitHub Actions on Linux, macOS and Windows.

On Windows, use `py` instead of `python`, and `py -m streamlit run app.py` if `streamlit` is not on the PATH.

### Repository structure

```
maritime-flow-alpha/
├── config.yaml              every parameter, split and event date
├── run_research.py          daily pipeline: indicators, correlations, strategies, robustness
├── explore_weekly.py        weekly data foundation: log changes, crisis charts, data checks
├── app.py                   Streamlit dashboard (presentation only)
├── src/
│   ├── data_loader.py       downloads, caching, metadata, manual fallback
│   ├── preprocessing.py     cleaning, calendar/trading-day alignment, publication lag
│   ├── weekly.py            weekly grid, log changes, robust scaling, data checks
│   ├── indicators.py        trailing means, rolling volatility, Z-scores, crossings
│   ├── correlation.py       correlations, lead-lag, effective sample size
│   ├── strategies.py        rule-based strategies A, B, C
│   ├── backtest.py          vectorized backtest, trade extraction
│   ├── metrics.py           performance metrics
│   ├── robustness.py        splits, parameter grids, sensitivities
│   └── visualization.py     matplotlib figures
├── tests/                   pytest suite
├── notebooks/               step-by-step walkthroughs
├── data/README.md           sources, schema, licences, limitations
└── results/                 figures, tables, reports (generated)
```

## References

* Arslanalp, S., Koepke, R. and Verschuur, J. (2021). *Tracking Trade from Space: An Application to Pacific Island Countries.* IMF Working Paper 2021/225.
* Caldara, D. and Iacoviello, M. (2022). Measuring Geopolitical Risk. *American Economic Review*, 112(4), 1194-1225.
* Lo, A. W. (2002). The Statistics of Sharpe Ratios. *Financial Analysts Journal*, 58(4), 36-52.
* Bartlett, M. S. (1946). On the theoretical specification and sampling properties of autocorrelated time-series. *Supplement to the JRSS*, 8(1), 27-41.
* IMF PortWatch: <https://portwatch.imf.org/>. Sources: UN Global Platform; IMF PortWatch.
* U.S. EIA via FRED: [DCOILBRENTEU](https://fred.stlouisfed.org/series/DCOILBRENTEU), [DCOILWTICO](https://fred.stlouisfed.org/series/DCOILWTICO).
* Event context for 2026: [Council on Foreign Relations conflict tracker](https://www.cfr.org/global-conflict-tracker/conflict/confrontation-between-united-states-and-iran), [Windward, 2 March 2026](https://windward.ai/blog/march-2-iran-war-maritime-intelligence-daily/), [CSIS, The Strait of Hormuz in 8 Charts](https://www.csis.org/analysis/strait-hormuz-8-charts).
