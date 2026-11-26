# Data

`python run_research.py` downloads every dataset into `data/raw/` on first use and reads the cached copy
afterwards (`--refresh` re-downloads). Raw files are not committed (`.gitignore`): they can be
reproduced, and redistribution is subject to the providers' terms. Each raw file has a
`*.meta.json` sidecar with source URL, retrieval time (UTC), row count and coverage, which the pipeline
collects into `results/tables/data_sources.csv`.

| File | Source | Access | Coverage used | Terms |
|---|---|---|---|---|
| `portwatch_chokepoints.csv` | IMF PortWatch, *Daily Chokepoint Transit Calls and Trade Volume Estimates* | ArcGIS REST API, `Daily_Chokepoints_Data/FeatureServer/0/query`, no key | 2019-01-01 to latest (2026-11-22 at retrieval) | [IMF terms](https://www.imf.org/external/terms.htm); cite "Sources: UN Global Platform; IMF PortWatch (portwatch.imf.org)" |
| `fred_DCOILBRENTEU.csv` | Europe Brent spot price FOB, U.S. EIA via [FRED](https://fred.stlouisfed.org/series/DCOILBRENTEU) | public CSV endpoint, no key | 2019 to latest | EIA data public domain; [FRED legal](https://fred.stlouisfed.org/legal/) |
| `fred_DCOILWTICO.csv` | WTI Cushing spot price, U.S. EIA via [FRED](https://fred.stlouisfed.org/series/DCOILWTICO) | public CSV endpoint, no key | 2019 to latest | as above |
| `gpr_daily.xls` | Caldara and Iacoviello daily Geopolitical Risk index | [matteoiacoviello.com/gpr.htm](https://www.matteoiacoviello.com/gpr.htm), original `.xls` kept byte-for-byte | 2019 to latest | see the author's page; cite Caldara and Iacoviello (2022) |
| `etf_BNO.csv`, `etf_USO.csv` (optional) | ETF adjusted closes | **not obtained** in the reference run (see below) | - | provider's terms |

`data/processed/` holds the cleaned outputs: `maritime_calendar_daily.csv` (wide, one row per UTC
calendar day), `oil_prices_trading_days.csv` (one row per date on which Brent *or* WTI traded) and
`merged_calendar_daily.csv` (calendar grid with prices and `is_trading_day_*` flags).

## PortWatch schema (verified 2026-11-25)

Fields returned by the service: `date` (UTC, date only), `year`, `month`, `day`, `portid`, `portname`,
`n_container`, `n_dry_bulk`, `n_general_cargo`, `n_roro`, `n_tanker`, `n_cargo`, `n_total`, and the
matching `capacity_*` fields. Chokepoints used: `chokepoint6` *Strait of Hormuz* and `chokepoint4`
*Bab el-Mandeb Strait*. Both series have 2,883 consecutive daily rows (no gaps, no duplicates).

What the fields mean, per the PortWatch dataset description:

* **`n_tanker`** - number of tankers whose transit through the chokepoint boundary is recorded on that
  date. A transit spanning several days is counted once, and the same ship is not counted again
  within 48 hours.
* **`capacity_tanker`** - estimated *trade volume* in metric tons: the vessel's deadweight tonnage
  multiplied by an estimated payload share derived from draught and hull characteristics. It is a
  modelled estimate, not reported cargo, and it is mass of all liquid cargo, not barrels of crude.
* **No transit direction.** The service does not split transits into inbound/outbound, so
  "entering vs leaving the Persian Gulf" and "northbound vs southbound in the Red Sea" cannot be
  separated with this dataset.
* **Tanker category is broad.** `tanker` is one of five vessel classes (container, dry bulk, general
  cargo, ro-ro, tanker) and includes crude, product and chemical tankers, and possibly other liquid-bulk carriers. No
  crude-only series is published, so transit counts are an imperfect *proxy* for crude flows.

The pipeline uses `n_tanker` (counts) by default; `traffic.measure: capacity_tanker` in `config.yaml`
switches every calculation to the tonnage estimate.

## Calendar days, trading days and publication timing

* Maritime data are **calendar-daily** (ships move on weekends; dates are UTC).
* FRED spot prices are **trading-daily**; holidays are blank and dropped. Brent (London assessment)
  and WTI (Cushing) have different holidays, so each benchmark keeps its own trading calendar.
* Maritime indicators (moving averages, volatility, Z-scores) are computed on the calendar grid and
  then sampled on trading days **at the latest date that would have been published**.
* **Publication delay.** PortWatch updates the dataset weekly. When the data were retrieved on
  Wednesday 2026-11-25, the latest observation was Sunday 2026-11-22. The default
  `availability: weekly_release` therefore assumes a Tuesday release covering data through the previous
  Sunday. The historical release schedule could not be verified, so this is an assumption. The
  backtests are tested against optimistic fixed lags of 1, 3, 7 and 14 days
  (`results/tables/sensitivity_data_availability.csv`).
* **Revisions.** AIS-derived counts can be revised when late satellite messages arrive or the
  methodology changes. Only the current vintage is available, so the historical results are **not
  point-in-time verified**.
* FRED/EIA spot prices are published with a short lag and are occasionally revised. Backtests assume the close of day *t* is known when the signal for day *t* is formed and,
  with the default `execution_delay: 2`, are filled at the close of day *t+1* and earn returns from day *t+2*.
  `execution_delay: 1` (fill at the same close) is reported only as an optimistic sensitivity case.

## Anomalies handled explicitly

* **Negative WTI (20 April 2020, FRED spot -36.98 USD/bbl).** A percentage return is undefined for a
  non-positive price. That day's return is set to NaN and flagged. The next positive price is compared
  with the last positive price before it (21 April: 8.91 / 18.27 - 1 = -51 %), so the crash stays in the
  return series. Rolling volatility skips the undefined observation.
* **Zero transits at Hormuz (79 days, mostly from March 2026).** Daily changes use
  `log(1 + x_t) - log(1 + x_{t-1})`, which is defined at zero.
* **Brent below 10 USD/bbl (April 2020).** These are valid positive prices and are kept as reported.

## Manual fallback

If an endpoint is unreachable, the loader stops with a `DataUnavailableError` naming the file to place
manually:

* PortWatch: export the *Daily Chokepoint Transit Calls* table from
  <https://portwatch.imf.org/datasets/3da2b9ca97684916b75c4013f95d18ab/about> (filter the two chokepoints)
  and save it as `data/raw/portwatch_chokepoints.csv` with the columns
  `date, portid, portname, n_tanker, capacity_tanker, n_total, capacity`.
* FRED: download the CSV from the series page and save it as `data/raw/fred_<SERIES>.csv`.
* GPR: save the `.xls` from the author's page as `data/raw/gpr_daily.xls`. The GPR analysis is
  skipped if the file is missing.

## Investable proxy (blocked in the reference run)

The repository implements a second backtest on oil ETFs (BNO for Brent, USO for WTI). It uses the
same functions, with oil volatility computed from the ETF's own returns. In the reference run Yahoo
Finance's public endpoint answered HTTP 429 (rate limited), so this backtest was **not run** and
no ETF results are reported. To run it, place daily data at `data/raw/etf_BNO.csv` and/or
`data/raw/etf_USO.csv` with the columns `date, close, adjclose` (adjusted close is used), or set
`data.etf.enabled: true` to try the download. ETF returns include roll yield and fund fees, so they
differ materially from spot returns, especially in 2020. No synthetic substitute is used.
