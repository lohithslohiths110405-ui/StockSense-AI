"""Charts and derived descriptive analysis for historical stock data."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _save_figure(data: pd.Series | pd.DataFrame, title: str, ylabel: str, path: Path) -> None:
    figure, axis = plt.subplots(figsize=(12, 6))
    data.plot(ax=axis)
    axis.set_title(title)
    axis.set_xlabel("Date")
    axis.set_ylabel(ylabel)
    axis.grid(alpha=0.3)
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)


def generate_eda_report(data: pd.DataFrame, output_directory: str | Path) -> dict[str, pd.DataFrame | Path]:
    """Create leakage-safe derived metrics and save EDA charts.

    Rolling features use only the current row and prior observations. Missing
    trading sessions are not reindexed or filled.
    """

    required = {"Close", "Volume"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"EDA requires columns: {', '.join(sorted(missing))}.")
    if not isinstance(data.index, pd.DatetimeIndex):
        raise ValueError("EDA data must use a DatetimeIndex.")

    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)
    analysis = data.copy()
    analysis["Daily Return"] = analysis["Close"].pct_change()
    analysis["Daily Volatility"] = analysis["Daily Return"].rolling(window=20, min_periods=2).std()
    analysis["MA 20"] = analysis["Close"].rolling(window=20, min_periods=20).mean()
    analysis["MA 50"] = analysis["Close"].rolling(window=50, min_periods=50).mean()

    _save_figure(
        analysis[["Close", "MA 20", "MA 50"]],
        "Closing Price Trend and Moving Averages",
        "Price",
        output_path / "closing_price_trend.png",
    )
    _save_figure(
        analysis["Daily Return"].dropna(),
        "Daily Percentage Returns",
        "Return",
        output_path / "daily_returns.png",
    )
    _save_figure(analysis["Volume"], "Trading Volume", "Volume", output_path / "trading_volume.png")
    _save_figure(
        analysis["Daily Volatility"].dropna(),
        "20-Day Rolling Daily Volatility",
        "Volatility",
        output_path / "daily_volatility.png",
    )

    numeric_data = analysis.select_dtypes(include=[np.number])
    correlation = numeric_data.corr()
    figure, axis = plt.subplots(figsize=(10, 8))
    image = axis.imshow(correlation, cmap="coolwarm", vmin=-1, vmax=1)
    axis.set_xticks(range(len(correlation.columns)), correlation.columns, rotation=45, ha="right")
    axis.set_yticks(range(len(correlation.columns)), correlation.columns)
    figure.colorbar(image, ax=axis, label="Correlation")
    axis.set_title("Numerical Feature Correlation")
    figure.tight_layout()
    figure.savefig(output_path / "feature_correlation.png", dpi=150)
    plt.close(figure)

    return {
        "data": analysis,
        "correlation": correlation,
        "output_directory": output_path,
    }
