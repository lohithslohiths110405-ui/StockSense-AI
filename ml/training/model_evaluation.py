"""Return and closing-price evaluation metrics and plots."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from ml.training.metrics import (
    directional_accuracy,
    evaluate_predictions,
    mape_with_exclusions,
    price_mape,
    r_squared,
    regression_metrics,
)


def _validate_arrays(
    actual: np.ndarray,
    predicted: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    actual_array = np.asarray(actual, dtype=float)
    predicted_array = np.asarray(predicted, dtype=float)
    if actual_array.shape != predicted_array.shape:
        raise ValueError("Actual and predicted arrays must have the same shape.")
    if actual_array.size == 0:
        raise ValueError("Cannot evaluate empty predictions.")
    if not np.isfinite(actual_array).all() or not np.isfinite(predicted_array).all():
        raise ValueError("Actual and predicted arrays must contain finite values.")
    return actual_array, predicted_array


def save_evaluation_plots(
    dates: pd.Index,
    actual_prices: np.ndarray,
    predicted_prices: np.ndarray,
    output_directory: str | Path,
) -> None:
    """Save actual-vs-predicted and residual plots."""

    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)
    actual_array, predicted_array = _validate_arrays(actual_prices, predicted_prices)
    residuals = actual_array - predicted_array

    figure, axis = plt.subplots(figsize=(12, 6))
    axis.plot(dates, actual_array, label="Actual close")
    axis.plot(dates, predicted_array, label="Predicted close")
    axis.set_title("Actual vs Predicted Next-Day Closing Price")
    axis.set_xlabel("Date")
    axis.set_ylabel("Closing price")
    axis.legend()
    axis.grid(alpha=0.3)
    figure.tight_layout()
    figure.savefig(output_path / "actual_vs_predicted.png", dpi=150)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(12, 6))
    axis.axhline(0, color="black", linewidth=1)
    axis.plot(dates, residuals)
    axis.set_title("Next-Day Closing Price Residuals")
    axis.set_xlabel("Date")
    axis.set_ylabel("Actual - predicted")
    axis.grid(alpha=0.3)
    figure.tight_layout()
    figure.savefig(output_path / "residuals.png", dpi=150)
    plt.close(figure)
