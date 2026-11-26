"""Static research figures (matplotlib). Functions take computed results and return a Figure.

Visual identity: white surface, near-black text, one recessive grid, fixed colours per entity
(colour-blind-checked pairs), no dual y-axes - series with different units go in stacked panels
or are indexed to a common base.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"
SHADE = "#efefef"
REGION_COLORS = {"hormuz": "#257de0", "bab_el_mandeb": "#f47230"}
REGION_LABELS = {"hormuz": "Strait of Hormuz", "bab_el_mandeb": "Bab el-Mandeb"}
BENCHMARK_COLORS = {"brent": "#00b894", "wti": "#6a4ce2"}
BENCHMARK_LABELS = {"brent": "Brent", "wti": "WTI"}
STRATEGY_COLORS = {"A": "#257de0", "B": "#f47230", "C": "#00b894", "Buy & hold": INK, "Cash": "#9c9c9c"}
STRATEGY_LABELS = {"A": "A: Volatility crossover", "B": "B: Flow momentum", "C": "C: Combined",
                   "Buy & hold": "Buy & hold", "Cash": "Cash"}
SPLIT_SHADES = {"development": "#ffffff", "validation": "#f4f4f4", "holdout": "#e9e9e9"}
DIVERGING = LinearSegmentedColormap.from_list(
    "blue_gray_red", ["#0f4a96", "#519ced", "#efefef", "#f08a8a", "#a51d1d"])

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": "DejaVu Sans", "font.size": 9.5, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.labelsize": 9.5, "axes.labelcolor": INK, "axes.edgecolor": "#bbbbbb",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "xtick.color": INK_SECONDARY, "ytick.color": INK_SECONDARY,
    "text.color": INK, "legend.frameon": False, "legend.fontsize": 8.5, "lines.linewidth": 1.4,
    "figure.dpi": 110,
    "svg.hashsalt": "maritime-flow-alpha",  # stable element ids -> SVGs only change when content changes
})


def save_figure(fig: plt.Figure, name: str, figures_dir: Path, dpi: int = 200, svg: bool = True) -> list[Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    paths = [figures_dir / f"{name}.png"]
    fig.savefig(paths[0], dpi=dpi, bbox_inches="tight", metadata={"Software": None})
    if svg:
        paths.append(figures_dir / f"{name}.svg")
        fig.savefig(paths[1], bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
    return paths


def _date_axis(ax, interval_months: int | None = None) -> None:
    locator = mdates.AutoDateLocator(minticks=4, maxticks=9) if interval_months is None \
        else mdates.MonthLocator(interval=interval_months)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    ax.margins(x=0.01)


def _marker_labels(ax, markers: list, fontsize: float = 7.5) -> None:
    """Dashed event lines with labels staggered vertically so neighbouring labels never collide."""
    for i, (date, label) in enumerate(markers):
        ax.axvline(pd.Timestamp(date), color=INK_SECONDARY, linewidth=0.8, linestyle="--")
        ax.text(pd.Timestamp(date), 0.98 - 0.11 * (i % 3), f" {label}", transform=ax.get_xaxis_transform(),
                fontsize=fontsize, color=INK_SECONDARY, va="top",
                bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 0.5, "alpha": 0.85})


def _source(fig: plt.Figure, text: str) -> None:
    fig.text(0.0, -0.02, text, fontsize=7.5, color=INK_SECONDARY, ha="left", va="top")


PORTWATCH_SOURCE = "Source: UN Global Platform; IMF PortWatch (portwatch.imf.org). Daily tanker transit calls, UTC dates."
FRED_SOURCE = "Source: U.S. EIA via FRED (DCOILBRENTEU, DCOILWTICO). Spot prices, USD per barrel."


# --------------------------------------------------------------------------- exploratory figures

def plot_tanker_traffic(traffic: pd.DataFrame, measure: str = "n_tanker") -> plt.Figure:
    fig, axes = plt.subplots(2, 1, figsize=(11, 5.6), sharex=True)
    for ax, region in zip(axes, REGION_COLORS):
        series = traffic[f"{region}_{measure}"]
        ax.plot(series.index, series, color=REGION_COLORS[region], alpha=0.25, linewidth=0.6, label="Daily")
        ax.plot(series.index, series.rolling(30, min_periods=30).mean(), color=REGION_COLORS[region],
                linewidth=1.8, label="30-day trailing mean")
        ax.set_title(REGION_LABELS[region])
        ax.set_ylabel("Tanker transits per day")
        ax.set_ylim(bottom=0)
        ax.legend(loc="upper left", ncols=2)
    _date_axis(axes[-1])
    fig.suptitle("Daily tanker transits through the two chokepoints", x=0.0, ha="left", fontsize=13,
                 fontweight="bold")
    fig.tight_layout()
    _source(fig, PORTWATCH_SOURCE)
    return fig


def plot_oil_prices(prices: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for benchmark in ("brent", "wti"):
        series = prices[benchmark].dropna()
        ax.plot(series.index, series, color=BENCHMARK_COLORS[benchmark], label=BENCHMARK_LABELS[benchmark])
    negative = prices["wti"][prices["wti"] <= 0]
    for date, value in negative.items():
        ax.annotate(f"WTI {value:.2f} USD/bbl\n{date:%d %b %Y}", xy=(date, value), xytext=(30, 10),
                    textcoords="offset points", fontsize=8, color=INK_SECONDARY,
                    arrowprops={"arrowstyle": "-", "color": INK_SECONDARY, "lw": 0.7})
    ax.axhline(0, color=INK_SECONDARY, linewidth=0.7)
    ax.set_ylabel("USD per barrel")
    ax.set_title("Brent and WTI spot prices")
    ax.legend(loc="upper left", ncols=2)
    _date_axis(ax)
    fig.tight_layout()
    _source(fig, FRED_SOURCE)
    return fig


def normalize_to_100(series: pd.Series) -> pd.Series:
    """Index a level series to 100 at its first valid, strictly positive value."""
    valid = series.dropna()
    base = valid[valid > 0]
    if base.empty:
        raise ValueError("Cannot normalize a series without a positive value")
    return series / base.iloc[0] * 100.0


def plot_normalized_comparison(traffic: pd.DataFrame, prices: pd.DataFrame, measure: str = "n_tanker",
                               smoothing: int = 30) -> plt.Figure:
    fig, axes = plt.subplots(2, 2, figsize=(12, 6.4), sharex=True, sharey=True)
    for row, region in enumerate(REGION_COLORS):
        smoothed = traffic[f"{region}_{measure}"].rolling(smoothing, min_periods=smoothing).mean()
        for col, benchmark in enumerate(("brent", "wti")):
            ax = axes[row, col]
            price = prices[benchmark].dropna()
            start = max(smoothed.first_valid_index(), price.index[0])
            ax.plot(smoothed.loc[start:].index, normalize_to_100(smoothed.loc[start:]),
                    color=REGION_COLORS[region], label=f"{REGION_LABELS[region]} tankers ({smoothing}d mean)")
            ax.plot(price.loc[start:].index, normalize_to_100(price.loc[start:]), color=INK, linewidth=1.1,
                    label=f"{BENCHMARK_LABELS[benchmark]} spot")
            ax.axhline(100, color=INK_SECONDARY, linewidth=0.6, linestyle=":")
            ax.set_title(f"{REGION_LABELS[region]} vs {BENCHMARK_LABELS[benchmark]}", fontsize=10)
            ax.legend(loc="upper left", fontsize=7.5)
            if col == 0:
                ax.set_ylabel("Index (first common date = 100)")
    for ax in axes[-1]:
        _date_axis(ax)
    fig.suptitle("Tanker traffic and oil prices indexed to a common start", x=0.0, ha="left",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    _source(fig, PORTWATCH_SOURCE + " " + FRED_SOURCE)
    return fig


def plot_rolling_averages(traffic: pd.DataFrame, prices: pd.DataFrame, windows: list[int],
                          measure: str = "n_tanker") -> plt.Figure:
    shades = {"hormuz": ["#9dc8f7", "#338ced", "#0f4a96"], "bab_el_mandeb": ["#f9c4a5", "#f47230", "#9c3a0c"]}
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, gridspec_kw={"height_ratios": [1, 1, 0.9]})
    for ax, region in zip(axes[:2], REGION_COLORS):
        series = traffic[f"{region}_{measure}"]
        ax.plot(series.index, series, color="#cccccc", linewidth=0.5, label="Daily")
        for shade, window in zip(shades[region], windows):
            ax.plot(series.index, series.rolling(window, min_periods=window).mean(), color=shade,
                    linewidth=1.0 + 0.3 * windows.index(window), label=f"{window}-day trailing mean")
        ax.set_title(f"{REGION_LABELS[region]}: trailing moving averages")
        ax.set_ylabel("Transits per day")
        ax.set_ylim(bottom=0)
        ax.legend(loc="upper left", ncols=4)
    for benchmark in ("brent", "wti"):
        series = prices[benchmark].dropna()
        axes[2].plot(series.index, series, color=BENCHMARK_COLORS[benchmark], label=BENCHMARK_LABELS[benchmark])
    axes[2].set_title("Oil spot prices")
    axes[2].set_ylabel("USD per barrel")
    axes[2].legend(loc="upper left", ncols=2)
    _date_axis(axes[-1])
    fig.tight_layout()
    _source(fig, PORTWATCH_SOURCE + " " + FRED_SOURCE)
    return fig


def _shade_condition(ax, condition: pd.Series, color: str = SHADE, label: str | None = None) -> None:
    active = condition.fillna(False).astype(bool)
    groups = (active != active.shift()).cumsum()
    first = True
    for _, block in active[active].groupby(groups[active]):
        ax.axvspan(block.index[0], block.index[-1], color=color, linewidth=0,
                   label=label if first else None, zorder=0)
        first = False


def plot_volatility_comparison(frame: pd.DataFrame, region: str, benchmark: str,
                               zoom_start: str | None = None) -> plt.Figure:
    zoom_start = zoom_start or str(frame.index[-1] - pd.DateOffset(months=18))
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), gridspec_kw={"height_ratios": [1, 1]})
    for ax, data, title in ((axes[0], frame, "Full sample"), (axes[1], frame.loc[zoom_start:], "Recent 18 months")):
        _shade_condition(ax, data["cond_A"], label="Tanker volatility above oil volatility")
        ax.plot(data.index, data["tanker_vol_z"], color=REGION_COLORS[region], linewidth=1.0,
                label=f"{REGION_LABELS[region]} tanker volatility (Z)")
        ax.plot(data.index, data["oil_vol_z"], color=INK, linewidth=1.0,
                label=f"{BENCHMARK_LABELS[benchmark]} return volatility (Z)")
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        ax.set_ylabel("Rolling Z-score")
        ax.set_title(title, fontsize=10)
        _date_axis(ax)
    axes[0].legend(loc="upper left", ncols=3, fontsize=8)
    fig.suptitle(f"Standardized rolling volatility: {REGION_LABELS[region]} tankers vs "
                 f"{BENCHMARK_LABELS[benchmark]}", x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    _source(fig, "Volatility = trailing std of daily changes; Z-score over a trailing window. Maritime data "
                 "sampled at the latest published date (weekly release).")
    return fig


def plot_crossover_signals(frame: pd.DataFrame, result: pd.DataFrame, region: str, benchmark: str,
                           start: str) -> plt.Figure:
    data = frame.loc[start:]
    held = result["position"].loc[start:]
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
    ax = axes[0]
    _shade_condition(ax, held > 0, label="Long position held")
    ax.plot(data.index, data["price"], color=BENCHMARK_COLORS[benchmark], label=f"{BENCHMARK_LABELS[benchmark]} spot")
    signal = data["signal_A"]
    entries = signal.index[(signal.diff() > 0)]
    exits = signal.index[(signal.diff() < 0)]
    ax.scatter(entries, data.loc[entries, "price"], marker="^", s=40, color="#257de0", edgecolor=SURFACE,
               linewidth=0.8, zorder=3, label="Entry signal")
    ax.scatter(exits, data.loc[exits, "price"], marker="v", s=40, color=INK, edgecolor=SURFACE,
               linewidth=0.8, zorder=3, label="Exit signal")
    ax.set_ylabel("USD per barrel")
    ax.set_title("Price with Strategy A signals (decided at the close)", fontsize=10)
    ax.legend(loc="upper left", ncols=4, fontsize=8)
    ax = axes[1]
    ax.plot(data.index, data["tanker_vol_z"], color=REGION_COLORS[region], linewidth=1.0,
            label=f"{REGION_LABELS[region]} tanker volatility (Z)")
    ax.plot(data.index, data["oil_vol_z"], color=INK, linewidth=1.0, label=f"{BENCHMARK_LABELS[benchmark]} volatility (Z)")
    ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
    ax.set_ylabel("Rolling Z-score")
    ax.legend(loc="upper left", ncols=2, fontsize=8)
    _date_axis(ax)
    fig.suptitle(f"Volatility crossover signals: {REGION_LABELS[region]} / {BENCHMARK_LABELS[benchmark]}",
                 x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_cross_correlation(ccfs: dict[str, pd.DataFrame], title: str) -> plt.Figure:
    fig, axes = plt.subplots(1, len(ccfs), figsize=(5.6 * len(ccfs), 3.8), sharey=True, squeeze=False)
    for ax, (label, ccf) in zip(axes[0], ccfs.items()):
        colors = np.where(ccf.index > 0, "#257de0", np.where(ccf.index < 0, "#9c9c9c", INK))
        ax.bar(ccf.index, ccf["correlation"], color=colors, width=0.7)
        ax.fill_between(ccf.index, -ccf["band"], ccf["band"], color=SHADE, zorder=0,
                        label="95 % band (i.i.d. approximation)")
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        ax.set_title(label, fontsize=10)
        ax.set_xlabel("Lag k (trading days); k > 0: tanker series leads oil")
        ax.legend(loc="lower left", fontsize=7.5)
    axes[0][0].set_ylabel("corr(tanker_t, oil_{t+k})")
    fig.suptitle(title, x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_lead_lag_heatmap(matrix: pd.DataFrame, title: str) -> plt.Figure:
    limit = max(np.nanmax(np.abs(matrix.values)), 0.05)
    fig, ax = plt.subplots(figsize=(12, 0.45 * len(matrix) + 1.8))
    image = ax.imshow(matrix.values, aspect="auto", cmap=DIVERGING, vmin=-limit, vmax=limit)
    ax.set_yticks(range(len(matrix)), matrix.index)
    lags = matrix.columns.to_numpy()
    ticks = [i for i, lag in enumerate(lags) if lag % 5 == 0]
    ax.set_xticks(ticks, lags[ticks])
    ax.set_xlabel("Lag k (trading days); k > 0: tanker series leads oil")
    ax.grid(False)
    zero = int(np.where(lags == 0)[0][0])
    ax.axvline(zero, color=INK, linewidth=0.8)
    colorbar = fig.colorbar(image, ax=ax, fraction=0.025, pad=0.01)
    colorbar.set_label("Pearson correlation")
    ax.set_title(title)
    fig.tight_layout()
    return fig


def plot_rolling_correlation(series: dict[str, pd.Series], title: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(11, 3.8))
    for label, values in series.items():
        region = "hormuz" if "Hormuz" in label else "bab_el_mandeb"
        ax.plot(values.index, values, color=REGION_COLORS[region], linewidth=1.1, label=label)
    ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
    ax.set_ylabel("Rolling Pearson correlation")
    ax.set_title(title)
    ax.legend(loc="upper left", ncols=2)
    _date_axis(ax)
    fig.tight_layout()
    return fig


def plot_event_studies(traffic: pd.DataFrame, prices: pd.DataFrame, events: list[dict],
                       measure: str = "n_tanker") -> plt.Figure:
    fig, axes = plt.subplots(len(events), 2, figsize=(12, 2.6 * len(events)), squeeze=False)
    for row, event in enumerate(events):
        start, end = pd.Timestamp(event["start"]), pd.Timestamp(event["end"])
        ax_traffic, ax_price = axes[row]
        for region in REGION_COLORS:
            series = traffic[f"{region}_{measure}"].rolling(7, min_periods=7).mean().loc[start:end]
            ax_traffic.plot(series.index, series, color=REGION_COLORS[region], label=REGION_LABELS[region])
        for benchmark in ("brent", "wti"):
            series = prices[benchmark].dropna().loc[start:end]
            ax_price.plot(series.index, series, color=BENCHMARK_COLORS[benchmark], label=BENCHMARK_LABELS[benchmark])
        _marker_labels(ax_traffic, event["markers"], fontsize=7)
        for date, _ in event["markers"]:
            ax_price.axvline(pd.Timestamp(date), color=INK_SECONDARY, linewidth=0.8, linestyle="--")
        for ax in (ax_traffic, ax_price):
            _date_axis(ax)
        ax_traffic.set_title(f"{event['name']}: tanker transits (7-day mean)", fontsize=9.5)
        ax_price.set_title(f"{event['name']}: spot prices", fontsize=9.5)
        ax_traffic.set_ylabel("Transits per day")
        ax_traffic.set_ylim(bottom=0)
        ax_price.set_ylabel("USD per barrel")
        if row == 0:
            ax_traffic.legend(loc="center left", fontsize=7.5)
            ax_price.legend(loc="lower left", fontsize=7.5)
    fig.suptitle("Event windows: tanker traffic and oil prices", x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    _source(fig, "Event dates from contemporaneous reporting (see README); the charts are descriptive, "
                 "not evidence of causation.")
    return fig


def plot_hero(traffic: pd.DataFrame, prices: pd.DataFrame, start: str, markers: list, measure: str = "n_tanker") -> plt.Figure:
    """Two stacked panels sharing the time axis: Hormuz tanker transits and Brent/WTI."""
    fig, axes = plt.subplots(2, 1, figsize=(11, 5.8), sharex=True, gridspec_kw={"height_ratios": [1, 1]})
    series = traffic[f"hormuz_{measure}"].loc[start:]
    axes[0].bar(series.index, series, color=REGION_COLORS["hormuz"], alpha=0.35, width=1.0, label="Daily")
    axes[0].plot(series.index, series.rolling(7, min_periods=7).mean(), color=REGION_COLORS["hormuz"],
                 linewidth=1.8, label="7-day trailing mean")
    axes[0].set_ylabel("Tanker transits per day")
    axes[0].set_title("Strait of Hormuz tanker transits")
    axes[0].legend(loc="upper right", ncols=2)
    for benchmark in ("brent", "wti"):
        price = prices[benchmark].dropna().loc[start:]
        axes[1].plot(price.index, price, color=BENCHMARK_COLORS[benchmark], label=BENCHMARK_LABELS[benchmark])
    axes[1].set_ylabel("USD per barrel")
    axes[1].set_title("Crude oil spot prices")
    axes[1].legend(loc="upper left", ncols=2)
    _marker_labels(axes[0], markers, fontsize=8)
    for date, _ in markers:
        axes[1].axvline(pd.Timestamp(date), color=INK_SECONDARY, linewidth=0.8, linestyle="--")
    _date_axis(axes[1], interval_months=2)
    fig.tight_layout()
    _source(fig, PORTWATCH_SOURCE + " " + FRED_SOURCE)
    return fig


# --------------------------------------------------------------------------- backtest figures

def _shade_splits(ax, splits: dict, last_date: pd.Timestamp) -> None:
    for name, (start, end) in splits.items():
        end = pd.Timestamp(end) if end else last_date
        if name != "development":
            ax.axvspan(pd.Timestamp(start), end, color=SPLIT_SHADES[name], linewidth=0, zorder=0)
        ax.text(pd.Timestamp(start), 0.015, f" {name}", transform=ax.get_xaxis_transform(), fontsize=7.5,
                color=INK_SECONDARY, va="bottom")


def plot_cumulative_returns_grid(results_by_pair: dict[tuple[str, str], dict[str, pd.DataFrame]]) -> plt.Figure:
    fig, axes = plt.subplots(2, 2, figsize=(12, 6.8), sharex=True, sharey=True)
    for ax, ((region, benchmark), results) in zip(axes.flat, results_by_pair.items()):
        for name, result in results.items():
            if name == "Cash":
                continue
            ax.plot(result.index, result["cumulative_return"] * 100, color=STRATEGY_COLORS[name],
                    linewidth=1.6 if name != "Buy & hold" else 1.1, label=STRATEGY_LABELS[name])
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        ax.set_title(f"{REGION_LABELS[region]} signals, {BENCHMARK_LABELS[benchmark]} returns", fontsize=10)
        _date_axis(ax)
    for ax in axes[:, 0]:
        ax.set_ylabel("Cumulative net return (%)")
    axes[0, 0].legend(loc="upper left", fontsize=7.5)
    fig.suptitle("Cumulative net returns by chokepoint and benchmark (spot proxy, 5 bp costs)", x=0.0,
                 ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    _source(fig, "Theoretical returns on FRED spot prices - not an executable investment. Long/cash, no leverage.")
    return fig


def plot_equity_curves(results: dict[str, pd.DataFrame], splits: dict, title: str, capital: float) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(11, 4.6))
    last = max(result.index[-1] for result in results.values())
    _shade_splits(ax, splits, last)
    for name, result in results.items():
        ax.plot(result.index, result["equity"], color=STRATEGY_COLORS[name],
                linewidth=1.8 if name in ("A", "B", "C") else 1.1,
                linestyle="--" if name == "Cash" else "-", label=STRATEGY_LABELS[name])
    for result in results.values():
        ax.annotate(f"{result['equity'].iloc[-1]:,.0f}", xy=(result.index[-1], result["equity"].iloc[-1]),
                    xytext=(4, 0), textcoords="offset points", fontsize=7.5, color=INK, va="center")
    ax.set_ylabel(f"Portfolio equity (USD, start {capital:,.0f})")
    ax.set_title(title)
    ax.legend(loc="upper left", ncols=5, fontsize=8)
    _date_axis(ax)
    fig.tight_layout()
    _source(fig, "Theoretical spot-price backtest: 5 bp per unit turnover, weekly-release data availability, fill at the next close.")
    return fig


def plot_drawdowns(results: dict[str, pd.DataFrame], title: str) -> plt.Figure:
    names = [name for name in results if name != "Cash"]
    fig, axes = plt.subplots(len(names), 1, figsize=(11, 1.6 * len(names) + 0.8), sharex=True, sharey=True)
    for ax, name in zip(axes, names):
        drawdown = results[name]["drawdown"] * 100
        ax.fill_between(drawdown.index, drawdown, 0, color=STRATEGY_COLORS[name], alpha=0.35, linewidth=0)
        ax.plot(drawdown.index, drawdown, color=STRATEGY_COLORS[name], linewidth=0.9)
        ax.text(0.005, 0.08, f"{STRATEGY_LABELS[name]}   max {drawdown.min():.1f} %", transform=ax.transAxes,
                fontsize=8.5, color=INK)
        ax.set_ylabel("%")
    _date_axis(axes[-1])
    fig.suptitle(title, x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_annual_returns(table: pd.DataFrame, title: str) -> plt.Figure:
    columns = [c for c in table.columns if c != "Cash"]
    fig, ax = plt.subplots(figsize=(11, 4.2))
    width = 0.8 / len(columns)
    x = np.arange(len(table.index))
    for i, name in enumerate(columns):
        ax.bar(x + (i - (len(columns) - 1) / 2) * width, table[name] * 100, width=width * 0.9,
               color=STRATEGY_COLORS[name], label=STRATEGY_LABELS[name])
    ax.axhline(0, color=INK_SECONDARY, linewidth=0.7)
    labels = [f"{year}" for year in table.index]
    labels[0] += "*"
    labels[-1] += "*"
    ax.set_xticks(x, labels)
    ax.set_ylabel("Calendar-year net return (%)")
    ax.set_title(title)
    ax.legend(loc="upper left", ncols=4, fontsize=8)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    _source(fig, "* partial year (warm-up at the start, data end in the last year).")
    return fig


def plot_parameter_heatmaps(grids: dict[str, pd.DataFrame], title: str, metric_label: str = "Sharpe ratio") -> plt.Figure:
    limit = max(max(np.nanmax(np.abs(grid.values)) for grid in grids.values()), 0.1)
    fig, axes = plt.subplots(1, len(grids), figsize=(4.4 * len(grids), 3.6), squeeze=False)
    for ax, (label, grid) in zip(axes[0], grids.items()):
        image = ax.imshow(grid.values, cmap=DIVERGING, vmin=-limit, vmax=limit, aspect="auto")
        ax.set_xticks(range(grid.shape[1]), grid.columns)
        ax.set_yticks(range(grid.shape[0]), grid.index)
        ax.set_xlabel("Z-score window (observations)")
        ax.set_ylabel("Volatility window (observations)")
        ax.set_title(label, fontsize=10)
        ax.grid(False)
        for (i, j), value in np.ndenumerate(grid.values):
            ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=8,
                    color=SURFACE if abs(value) > 0.6 * limit else INK)
    colorbar = fig.colorbar(image, ax=axes[0].tolist(), fraction=0.02, pad=0.02)
    colorbar.set_label(metric_label)
    fig.suptitle(title, x=0.0, ha="left", fontsize=13, fontweight="bold", y=1.04)
    return fig


def plot_sensitivity_lines(panels: dict[str, pd.DataFrame], title: str, ylabel: str = "Sharpe ratio") -> plt.Figure:
    fig, axes = plt.subplots(1, len(panels), figsize=(4.3 * len(panels), 3.6), sharey=True, squeeze=False)
    for ax, (label, table) in zip(axes[0], panels.items()):
        x = np.arange(len(table.index))
        for name in table.columns:
            ax.plot(x, table[name], color=STRATEGY_COLORS[name], marker="o", markersize=5,
                    markeredgecolor=SURFACE, label=STRATEGY_LABELS[name])
        ax.set_xticks(x, table.index)
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        ax.set_xlabel(label)
    axes[0][0].set_ylabel(ylabel)
    axes[0][0].legend(loc="best", fontsize=7.5)
    fig.suptitle(title, x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- weekly data foundation

def _shade_weeks(ax, mask: pd.Series, label: str | None = None) -> None:
    """Shade the Saturday-Friday span of every flagged week."""
    first = True
    for week_end in mask.index[mask.fillna(False).astype(bool)]:
        ax.axvspan(week_end - pd.Timedelta(days=6), week_end, color=SHADE, linewidth=0, zorder=0,
                   label=label if first else None)
        first = False


def plot_weekly_log_index(panels: dict[str, pd.DataFrame], benchmark: str) -> plt.Figure:
    """Cumulative weekly log changes of tanker transits and oil price on one axis (log points)."""
    fig, axes = plt.subplots(len(panels), 1, figsize=(11, 3.4 * len(panels)), sharex=True, squeeze=False)
    for ax, (region, panel) in zip(axes[:, 0], panels.items()):
        ax.plot(panel.index, panel["cum_log_tanker"], color=REGION_COLORS[region], linewidth=1.6,
                label=f"{REGION_LABELS[region]} tanker transits")
        ax.plot(panel.index, panel["cum_log_oil"], color=INK, linewidth=1.3, label=f"{BENCHMARK_LABELS[benchmark]} price")
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        ax.set_ylabel("Cumulative log change")
        ax.set_title(REGION_LABELS[region], fontsize=10)
        ax.legend(loc="lower left", ncols=2)
        _date_axis(ax)
    fig.suptitle("Weekly log changes, accumulated since the first week (0 = start level)", x=0.0, ha="left",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    _source(fig, "log(x_t / x_0): +0.69 = doubled, -0.69 = halved. Weeks Saturday-Friday; tanker = weekly sum, "
                 "oil = last close of the week.")
    return fig


def _clipped_line(ax, series: pd.Series, limit: float, color: str, label: str) -> int:
    """Plot a line clipped to +-limit and mark clipped weeks with a triangle at the edge."""
    ax.plot(series.index, series.clip(-limit, limit), color=color, linewidth=1.0, label=label)
    high, low = series[series > limit], series[series < -limit]
    ax.scatter(high.index, [limit * 0.97] * len(high), marker="^", s=18, color=color, zorder=3)
    ax.scatter(low.index, [-limit * 0.97] * len(low), marker="v", s=18, color=color, zorder=3)
    return len(high) + len(low)


def plot_weekly_log_changes(panel: pd.DataFrame, region: str, benchmark: str, raw_limit: float = 0.6,
                            z_limit: float = 6.0) -> plt.Figure:
    """Weekly log changes overlaid: raw (common scale) and robustly standardized.

    Values beyond the axis limits are drawn at the edge as triangles, so normal weeks stay readable.
    """
    from .weekly import robust_standardize

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True)
    for ax, scaled in zip(axes, (False, True)):
        tanker = robust_standardize(panel["dlog_tanker"]) if scaled else panel["dlog_tanker"]
        oil = robust_standardize(panel["dlog_oil"]) if scaled else panel["dlog_oil"]
        limit = z_limit if scaled else raw_limit
        _shade_weeks(ax, panel["low_count"], label="< 50 transits per week (counting noise)")
        clipped = _clipped_line(ax, tanker, limit, REGION_COLORS[region], f"{REGION_LABELS[region]} tanker transits")
        clipped += _clipped_line(ax, oil, limit, INK, f"{BENCHMARK_LABELS[benchmark]} price")
        ax.set_ylim(-limit, limit)
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        ax.set_ylabel("Robust std. deviations" if scaled else "Weekly log change")
        title = ("Robust-standardized: each series divided by 1.48 x its median absolute deviation" if scaled
                 else "Raw log changes on a common scale")
        if clipped:
            title += f"  ({clipped} weeks beyond the axis, shown as triangles)"
        ax.set_title(title, fontsize=10)
        _date_axis(ax)
    axes[0].legend(loc="lower left", ncols=3, fontsize=8)
    fig.suptitle(f"Weekly log changes: {REGION_LABELS[region]} tankers vs {BENCHMARK_LABELS[benchmark]}",
                 x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    return fig


def plot_weekly_scatter(panels: dict[str, pd.DataFrame], benchmark: str) -> plt.Figure:
    """Tanker log change vs oil log change in the same week and in the following week."""
    fig, axes = plt.subplots(len(panels), 2, figsize=(11, 4.6 * len(panels)), squeeze=False)
    for row, (region, panel) in enumerate(panels.items()):
        for col, shift in enumerate((0, -1)):
            ax = axes[row, col]
            data = pd.DataFrame({"x": panel["dlog_tanker"], "y": panel["dlog_oil"].shift(shift),
                                 "low": panel["low_count"]}).dropna()
            normal, low = data[~data["low"].astype(bool)], data[data["low"].astype(bool)]
            ax.scatter(normal["x"], normal["y"], s=14, color=REGION_COLORS[region], alpha=0.55, linewidth=0,
                       label=f"normal weeks (n={len(normal)})")
            if len(low):
                ax.scatter(low["x"], low["y"], s=22, facecolor="none", edgecolor=INK_SECONDARY, linewidth=0.8,
                           label=f"< 50 transits (n={len(low)})")
            ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
            ax.axvline(0, color=INK_SECONDARY, linewidth=0.6)
            # Axis fitted to the normal weeks; extreme low-count weeks would otherwise squash the cloud.
            x_limit = max(normal["x"].abs().max(), 0.1) * 1.15
            outside = int((data["x"].abs() > x_limit).sum())
            ax.set_xlim(-x_limit, x_limit)
            if outside:
                ax.text(0.98, 0.03 + 0.1, f"{outside} low-count weeks outside view", transform=ax.transAxes,
                        ha="right", fontsize=7.5, color=INK_SECONDARY)
            r_all, r_normal = data["x"].corr(data["y"]), normal["x"].corr(normal["y"])
            ax.text(0.02, 0.97, f"r = {r_all:.2f} (all)\nr = {r_normal:.2f} (normal weeks)", transform=ax.transAxes,
                    va="top", fontsize=8.5, color=INK, bbox={"facecolor": SURFACE, "edgecolor": "none", "alpha": 0.85})
            when = "same week" if shift == 0 else "following week"
            ax.set_title(f"{REGION_LABELS[region]}: oil change in the {when}", fontsize=10)
            ax.set_xlabel("Tanker transits, weekly log change")
            ax.set_ylabel(f"{BENCHMARK_LABELS[benchmark]}, weekly log change")
            ax.legend(loc="lower right", fontsize=7.5)
    fig.suptitle("Do tanker changes and oil price changes line up week by week?", x=0.0, ha="left",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    _source(fig, "Each dot is one week (Saturday-Friday). A usable relationship would show as a tilted cloud; "
                 "a round cloud means no linear relationship.")
    return fig


def plot_crisis_timeline(panel: pd.DataFrame, region: str, benchmark: str, start: str, phases: list[dict],
                         notes: list[dict]) -> plt.Figure:
    """Weekly transits and weekly oil close through a disruption, with shaded phases and short notes.

    ``phases``: dicts with start, end, label (shaded spans). ``notes``: dicts with date, panel (0/1), text.
    """
    data = panel.loc[start:]
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.2), sharex=True, gridspec_kw={"height_ratios": [1, 1]})
    axes[0].bar(data.index - pd.Timedelta(days=3), data["transits"], width=6, color=REGION_COLORS[region],
                label="Tanker transits per week")
    axes[0].set_ylabel("Transits per week")
    axes[0].set_title(f"{REGION_LABELS[region]}: tanker transits per week (Saturday-Friday)", fontsize=10)
    axes[1].plot(data.index, data["close"], color=INK, marker="o", markersize=3.5, linewidth=1.5,
                 label=f"{BENCHMARK_LABELS[benchmark]} weekly close")
    axes[1].set_ylabel("USD per barrel")
    axes[1].set_title(f"{BENCHMARK_LABELS[benchmark]} spot, last close of the week", fontsize=10)
    for i, phase in enumerate(phases):
        for ax in axes:
            ax.axvspan(pd.Timestamp(phase["start"]), pd.Timestamp(phase["end"]), color=SHADE if i % 2 == 0 else "#e2e2e2",
                       linewidth=0, zorder=0)
        axes[0].text(pd.Timestamp(phase["start"]), 0.97 - 0.08 * (i % 2), f" {phase['label']}",
                     transform=axes[0].get_xaxis_transform(), fontsize=8, color=INK_SECONDARY, va="top")
    for note in notes:
        ax = axes[note["panel"]]
        date = pd.Timestamp(note["date"])
        column = "transits" if note["panel"] == 0 else "close"
        value = float(data.loc[date, column])
        ax.annotate(note["text"], xy=(date, value), xytext=note.get("offset", (15, 15)), textcoords="offset points",
                    fontsize=8, color=INK, ha=note.get("ha", "left"),
                    bbox={"facecolor": SURFACE, "edgecolor": "#cccccc", "pad": 2.5, "linewidth": 0.6},
                    arrowprops={"arrowstyle": "-", "color": INK_SECONDARY, "lw": 0.7})
    for ax in axes:
        ax.legend(loc="upper right", fontsize=8)
    _date_axis(axes[1], interval_months=1)
    fig.suptitle("The 2026 disruption week by week: transits and price move against each other",
                 x=0.0, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    _source(fig, PORTWATCH_SOURCE + " " + FRED_SOURCE)
    return fig


def plot_level_regimes(panel: pd.DataFrame, region: str, benchmark: str, crisis_start: str,
                       labels: dict[str, str]) -> plt.Figure:
    """Weekly transit level vs oil price level: normal years as a cloud, the crisis as a connected path."""
    normal = panel.loc[: pd.Timestamp(crisis_start) - pd.Timedelta(days=1)]
    crisis = panel.loc[crisis_start:]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(normal["transits"], normal["close"], s=14, color="#b8b8b8", linewidth=0,
               label=f"Weeks before {pd.Timestamp(crisis_start):%b %Y} (n={len(normal)})")
    ax.plot(crisis["transits"], crisis["close"], color=REGION_COLORS[region], linewidth=0.8, alpha=0.35)
    ax.scatter(crisis["transits"], crisis["close"], s=26, color=REGION_COLORS[region], edgecolor=SURFACE, linewidth=0.6,
               zorder=3, label=f"Crisis weeks from {pd.Timestamp(crisis_start):%d %b %Y} (n={len(crisis)}), connected in time order")
    for date, text in labels.items():
        row = panel.loc[pd.Timestamp(date)]
        ax.annotate(text, xy=(row["transits"], row["close"]), xytext=(8, 6), textcoords="offset points", fontsize=8,
                    color=INK, bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1, "alpha": 0.85})
    ax.set_xscale("symlog", linthresh=10)
    ax.set_xlim(left=0)
    ax.set_xticks([0, 5, 10, 20, 50, 100, 200, 400], ["0", "5", "10", "20", "50", "100", "200", "400"])
    r_normal = np.corrcoef(np.log(normal["transits"]), np.log(normal["close"]))[0, 1]
    r_crisis = np.corrcoef(np.log(crisis["transits"]), np.log(crisis["close"]))[0, 1]
    ax.text(0.02, 0.97, f"Correlation of log levels:\nbefore the crisis  r = {r_normal:+.2f}\nduring the crisis  r = {r_crisis:+.2f}",
            transform=ax.transAxes, va="top", fontsize=8.5, bbox={"facecolor": SURFACE, "edgecolor": "#cccccc", "pad": 4})
    ax.set_xlabel("Tanker transits per week (log-like scale)")
    ax.set_ylabel(f"{BENCHMARK_LABELS[benchmark]} weekly close, USD per barrel")
    ax.legend(loc="lower right", fontsize=8)
    ax.set_title(f"{REGION_LABELS[region]}: the sign of the level relationship flips in the crisis", fontsize=12)
    fig.tight_layout()
    _source(fig, "Level correlations of trending, autocorrelated series overstate significance; the chart is descriptive.")
    return fig
