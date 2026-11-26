"""Download and cache the raw datasets (IMF PortWatch, FRED, optional ETF prices).

Raw files are stored exactly as received (converted to CSV where the source is JSON) together with a
``*.meta.json`` sidecar recording source URL, retrieval time, row count and coverage.
If a download fails and no cached file exists, a ``DataUnavailableError`` explains the manual fallback.
"""

from __future__ import annotations

import hashlib
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

PORTWATCH_FIELDS = [
    "date", "portid", "portname", "n_tanker", "capacity_tanker", "n_total", "capacity",
]
PORTWATCH_PAGE_SIZE = 2000


class DataUnavailableError(RuntimeError):
    """Raised when a dataset can neither be downloaded nor found in the local cache."""


def _write_meta(path: Path, meta: dict) -> None:
    path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, default=str))


def file_sha256(path: Path) -> str:
    """SHA-256 checksum of a file: documents exactly which data vintage an analysis used."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_meta(path: Path) -> dict:
    meta_path = Path(path).with_suffix(".meta.json")
    return json.loads(meta_path.read_text()) if meta_path.exists() else {}


def _get(url: str, params: dict | None, timeout: int, retries: int = 3) -> requests.Response:
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            # Default requests User-Agent on purpose: FRED drops connections for some custom agents.
            response = requests.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.RequestException as error:
            last_error = error
            time.sleep(2 ** attempt)
    raise ConnectionError(f"GET {url} failed after {retries} attempts: {last_error}")


def _cached_or_download(path: Path, refresh: bool, download, manual_hint: str) -> pd.DataFrame:
    if path.exists() and not refresh:
        return pd.read_csv(path)
    try:
        frame, meta = download()
    except Exception as error:  # network, HTTP or schema problems
        if path.exists():
            print(f"[warn] refresh of {path.name} failed ({error}); using cached copy")
            return pd.read_csv(path)
        raise DataUnavailableError(
            f"Could not download {path.name}: {error}\nManual fallback: {manual_hint}\n"
            f"Save the file as {path} and re-run."
        ) from error
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    meta.update(retrieved_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                rows=len(frame))
    _write_meta(path, meta)
    return frame


# --------------------------------------------------------------------------- IMF PortWatch

def download_portwatch(query_url: str, portnames: list[str], start_date: str,
                       timeout: int = 60) -> tuple[pd.DataFrame, dict]:
    """Page through the PortWatch ArcGIS feature service for the requested chokepoints."""
    names = ", ".join(f"'{name}'" for name in portnames)
    where = f"portname IN ({names}) AND date >= DATE '{start_date}'"
    rows, offset = [], 0
    while True:
        params = {
            "where": where, "outFields": ",".join(PORTWATCH_FIELDS), "orderByFields": "date ASC, portid ASC",
            "resultOffset": offset, "resultRecordCount": PORTWATCH_PAGE_SIZE,
            "returnGeometry": "false", "f": "json",
        }
        payload = _get(query_url, params, timeout).json()
        if "error" in payload:
            raise ValueError(f"PortWatch API error: {payload['error']}")
        features = payload.get("features", [])
        rows.extend(feature["attributes"] for feature in features)
        if not payload.get("exceededTransferLimit") and len(features) < PORTWATCH_PAGE_SIZE:
            break
        offset += len(features)
    frame = pd.DataFrame(rows)
    missing = set(PORTWATCH_FIELDS) - set(frame.columns)
    if frame.empty or missing:
        raise ValueError(f"Unexpected PortWatch response (rows={len(frame)}, missing fields={missing})")
    frame = frame[PORTWATCH_FIELDS].sort_values(["portname", "date"]).reset_index(drop=True)
    meta = {
        "source": "IMF PortWatch - Daily Chokepoint Transit Calls and Trade Volume Estimates",
        "url": query_url, "where": where,
        "coverage": [str(frame["date"].min()), str(frame["date"].max())],
        "license": "IMF terms of use, https://www.imf.org/external/terms.htm. "
                   "Citation: 'Sources: UN Global Platform; IMF PortWatch (portwatch.imf.org).'",
    }
    return frame, meta


def load_portwatch(config: dict, root: Path) -> pd.DataFrame:
    data_cfg = config["data"]
    path = root / data_cfg["raw_dir"] / "portwatch_chokepoints.csv"
    portnames = list(data_cfg["chokepoints"].values())
    return _cached_or_download(
        path, data_cfg["refresh"],
        lambda: download_portwatch(data_cfg["portwatch_query_url"], portnames,
                                   data_cfg["start_date"], data_cfg["request_timeout_seconds"]),
        "open https://portwatch.imf.org/datasets/3da2b9ca97684916b75c4013f95d18ab/about (Daily Chokepoint "
        "Transit Calls), filter the two chokepoints, download CSV and keep columns " + ", ".join(PORTWATCH_FIELDS),
    )


# --------------------------------------------------------------------------- FRED

def download_fred(csv_url: str, series_id: str, timeout: int = 60) -> tuple[pd.DataFrame, dict]:
    url = csv_url.format(series_id=series_id)
    text = _get(url, None, timeout).text
    frame = pd.read_csv(io.StringIO(text))
    if frame.shape[1] != 2 or series_id not in frame.columns:
        raise ValueError(f"Unexpected FRED CSV header for {series_id}: {list(frame.columns)}")
    frame.columns = ["date", series_id]
    meta = {
        "source": f"FRED, Federal Reserve Bank of St. Louis, series {series_id} (original source: U.S. EIA)",
        "url": url,
        "coverage": [str(frame["date"].min()), str(frame["date"].max())],
        "license": "EIA data are public domain; FRED terms: https://fred.stlouisfed.org/legal/",
    }
    return frame, meta


def load_fred(config: dict, root: Path, series_id: str) -> pd.DataFrame:
    data_cfg = config["data"]
    path = root / data_cfg["raw_dir"] / f"fred_{series_id}.csv"
    return _cached_or_download(
        path, data_cfg["refresh"],
        lambda: download_fred(data_cfg["fred_csv_url"], series_id, data_cfg["request_timeout_seconds"]),
        f"download https://fred.stlouisfed.org/series/{series_id} -> 'Download' -> CSV",
    )


# --------------------------------------------------------------------------- ETF proxy (optional)

def download_etf(chart_url: str, ticker: str, start_date: str, timeout: int = 60) -> tuple[pd.DataFrame, dict]:
    start = int(pd.Timestamp(start_date, tz="UTC").timestamp())
    params = {"period1": start, "period2": int(time.time()), "interval": "1d", "events": "div,split"}
    payload = _get(chart_url.format(ticker=ticker), params, timeout).json()
    result = payload["chart"]["result"][0]
    dates = pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert(
        result["meta"]["exchangeTimezoneName"]).date
    quote = result["indicators"]["quote"][0]
    frame = pd.DataFrame({
        "date": pd.to_datetime(dates).strftime("%Y-%m-%d"),
        "close": quote["close"],
        "adjclose": result["indicators"]["adjclose"][0]["adjclose"],
    }).dropna()
    meta = {
        "source": f"Yahoo Finance chart endpoint, ticker {ticker} (split/distribution-adjusted close)",
        "url": chart_url.format(ticker=ticker),
        "coverage": [frame["date"].min(), frame["date"].max()],
        "license": "Yahoo terms of service: personal, non-commercial use. Do not redistribute; not committed.",
    }
    return frame, meta


def load_etf(config: dict, root: Path, ticker: str) -> pd.DataFrame:
    data_cfg = config["data"]
    path = root / data_cfg["raw_dir"] / f"etf_{ticker}.csv"
    return _cached_or_download(
        path, data_cfg["refresh"],
        lambda: download_etf(data_cfg["etf"]["chart_url"], ticker, data_cfg["start_date"],
                             data_cfg["request_timeout_seconds"]),
        f"export daily adjusted closes for {ticker} (columns date, close, adjclose)",
    )


# --------------------------------------------------------------------------- Geopolitical risk index

def load_gpr(config: dict, root: Path) -> pd.DataFrame:
    """Caldara-Iacoviello daily Geopolitical Risk index; the original .xls is kept byte-for-byte."""
    data_cfg = config["data"]
    path = root / data_cfg["raw_dir"] / "gpr_daily.xls"
    if not path.exists() or data_cfg["refresh"]:
        try:
            content = _get(data_cfg["gpr_url"], None, data_cfg["request_timeout_seconds"]).content
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            _write_meta(path, {
                "source": "Caldara, D. and Iacoviello, M. (2022), Measuring Geopolitical Risk, AER 112(4)",
                "url": data_cfg["gpr_url"],
                "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "license": "Terms: see https://www.matteoiacoviello.com/gpr.htm; cite Caldara and Iacoviello (2022)",
            })
        except ConnectionError as error:
            if not path.exists():
                raise DataUnavailableError(
                    f"Could not download the GPR index: {error}\nManual fallback: download "
                    f"{data_cfg['gpr_url']} and save it as {path}.") from error
    frame = pd.read_excel(path)
    frame = frame[["DAY", "GPRD"]].dropna()
    frame["date"] = pd.to_datetime(frame["DAY"].astype(int).astype(str), format="%Y%m%d")
    return frame[["date", "GPRD"]]


def load_all(config: dict, root: Path) -> dict[str, pd.DataFrame]:
    """Load every raw dataset; the ETF proxy is skipped (with a message) if it is unavailable."""
    data_cfg = config["data"]
    raw = {"portwatch": load_portwatch(config, root)}
    for benchmark, series_id in data_cfg["fred_series"].items():
        raw[f"fred_{benchmark}"] = load_fred(config, root, series_id)
    try:
        raw["gpr"] = load_gpr(config, root)
    except DataUnavailableError as error:
        print(f"[info] GPR index unavailable, geopolitical regime split skipped:\n{error}")
    for benchmark, ticker in data_cfg["etf"]["tickers"].items():
        cached = (root / data_cfg["raw_dir"] / f"etf_{ticker}.csv").exists()
        if cached or data_cfg["etf"]["enabled"]:  # a manually placed file is always used
            try:
                raw[f"etf_{benchmark}"] = load_etf(config, root, ticker)
            except DataUnavailableError as error:
                print(f"[info] ETF proxy {ticker} unavailable, investable-proxy backtest skipped:\n{error}")
    return raw
