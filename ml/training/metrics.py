"""Pure numerical metrics for closing-price and daily-return evaluation."""

from typing import Any

import numpy as np


def validate_arrays(actual: np.ndarray, predicted: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    actual_array = np.asarray(actual, dtype=float)
    predicted_array = np.asarray(predicted, dtype=float)
    if actual_array.shape != predicted_array.shape:
        raise ValueError("Actual and predicted arrays must have the same shape.")
    if actual_array.size == 0:
        raise ValueError("Cannot evaluate empty predictions.")
    return actual_array, predicted_array


def _finite_pairs(
    actual: np.ndarray,
    predicted: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, int]:
    actual_array, predicted_array = validate_arrays(actual, predicted)
    valid = np.isfinite(actual_array) & np.isfinite(predicted_array)
    return actual_array[valid], predicted_array[valid], int(actual_array.size - valid.sum())


def regression_metrics(
    actual: np.ndarray,
    predicted: np.ndarray,
) -> dict[str, float | None]:
    actual_array, predicted_array, _ = _finite_pairs(actual, predicted)
    if not actual_array.size:
        return {"mae": None, "rmse": None}
    errors = predicted_array - actual_array
    return {
        "mae": float(np.mean(np.abs(errors))),
        "rmse": float(np.sqrt(np.mean(errors**2))),
    }


def mape_with_exclusions(
    actual: np.ndarray,
    predicted: np.ndarray,
) -> dict[str, float | int | None]:
    actual_array, predicted_array = validate_arrays(actual, predicted)
    valid = (
        np.isfinite(actual_array)
        & np.isfinite(predicted_array)
        & (actual_array != 0)
    )
    excluded = int(actual_array.size - np.count_nonzero(valid))
    if not np.any(valid):
        return {
            "mape_percent": None,
            "excluded_observations": excluded,
            "evaluated_observations": 0,
        }
    percentage_errors = (
        np.abs(
            (actual_array[valid] - predicted_array[valid])
            / actual_array[valid]
        )
        * 100
    )
    return {
        "mape_percent": float(np.mean(percentage_errors)),
        "excluded_observations": excluded,
        "evaluated_observations": int(np.count_nonzero(valid)),
    }


def price_mape(actual: np.ndarray, predicted: np.ndarray) -> float | None:
    """Return MAPE as a percentage, preserving the legacy helper API."""

    return mape_with_exclusions(actual, predicted)["mape_percent"]


def r_squared(actual: np.ndarray, predicted: np.ndarray) -> float | None:
    actual_array, predicted_array, _ = _finite_pairs(actual, predicted)
    if actual_array.size < 2 or np.isclose(np.var(actual_array), 0.0):
        return None
    residual_sum = float(np.sum((actual_array - predicted_array) ** 2))
    total_sum = float(np.sum((actual_array - np.mean(actual_array)) ** 2))
    if total_sum == 0:
        return None
    return 1.0 - residual_sum / total_sum


def directional_accuracy(
    actual_returns: np.ndarray,
    predicted_returns: np.ndarray,
) -> float | None:
    actual_array, predicted_array, _ = _finite_pairs(actual_returns, predicted_returns)
    if not actual_array.size:
        return None
    return float(np.mean(np.sign(actual_array) == np.sign(predicted_array)) * 100)


def evaluate_predictions(
    actual_returns: np.ndarray,
    predicted_returns: np.ndarray,
    actual_prices: np.ndarray,
    predicted_prices: np.ndarray,
    *,
    price_unit: str = "currency units",
) -> dict[str, Any]:
    actual_return_array, predicted_return_array = validate_arrays(
        actual_returns, predicted_returns
    )
    actual_price_array, predicted_price_array = validate_arrays(
        actual_prices, predicted_prices
    )
    if actual_return_array.shape != actual_price_array.shape:
        raise ValueError("Price and return observations must be aligned.")

    price_mape = mape_with_exclusions(actual_prices, predicted_prices)
    return_mape = mape_with_exclusions(actual_returns, predicted_returns)
    _, _, price_excluded = _finite_pairs(actual_prices, predicted_prices)
    _, _, return_excluded = _finite_pairs(actual_returns, predicted_returns)
    return {
        "closing_price": {
            **regression_metrics(actual_prices, predicted_prices),
            "r2": r_squared(actual_prices, predicted_prices),
            "observations": int(actual_price_array.size - price_excluded),
            "excluded_observations": price_excluded,
            "mape_percent": price_mape["mape_percent"],
            "mape_excluded_observations": price_mape["excluded_observations"],
            "mape_evaluated_observations": price_mape["evaluated_observations"],
            "unit": price_unit,
        },
        "daily_return": {
            **regression_metrics(actual_returns, predicted_returns),
            "r2": r_squared(actual_returns, predicted_returns),
            "observations": int(actual_return_array.size - return_excluded),
            "excluded_observations": return_excluded,
            "mape_percent": return_mape["mape_percent"],
            "mape_excluded_observations": return_mape["excluded_observations"],
            "mape_evaluated_observations": return_mape["evaluated_observations"],
            "unit": "decimal return",
        },
        "observations": int(
            np.count_nonzero(
                np.isfinite(actual_return_array)
                & np.isfinite(predicted_return_array)
                & np.isfinite(actual_price_array)
                & np.isfinite(predicted_price_array)
            )
        ),
        "directional_accuracy_percent": directional_accuracy(
            actual_return_array,
            predicted_return_array,
        ),
    }


def compare_to_baseline(
    model_metrics: dict[str, Any],
    baseline_metrics: dict[str, Any],
) -> dict[str, Any]:
    """Compare each metric with the baseline using its correct direction."""

    comparisons: dict[str, Any] = {}
    for metric_space in ("closing_price", "daily_return"):
        model_space = model_metrics[metric_space]
        baseline_space = baseline_metrics[metric_space]
        metric_comparisons: dict[str, Any] = {}
        for metric_name in ("mae", "rmse", "r2", "mape_percent"):
            model_value = model_space[metric_name]
            baseline_value = baseline_space[metric_name]
            if model_value is None or baseline_value is None:
                status = "unavailable"
                delta = None
            else:
                delta = float(model_value - baseline_value)
                if np.isclose(delta, 0.0):
                    status = "equal"
                elif (delta < 0 and metric_name != "r2") or (
                    delta > 0 and metric_name == "r2"
                ):
                    status = "improved"
                else:
                    status = "regressed"
            metric_comparisons[metric_name] = {
                "model": model_value,
                "baseline": baseline_value,
                "delta_model_minus_baseline": delta,
                "status": status,
            }

        errors = [
            metric_comparisons[name]["status"] for name in ("mae", "rmse")
        ]
        if errors == ["improved", "improved"]:
            overall = "improved"
        elif errors == ["regressed", "regressed"]:
            overall = "regressed"
        elif all(status in {"improved", "equal"} for status in errors):
            overall = "improved_or_equal"
        elif all(status in {"regressed", "equal"} for status in errors):
            overall = "regressed_or_equal"
        elif "unavailable" in errors:
            overall = "unavailable"
        else:
            overall = "mixed"

        comparisons[metric_space] = {
            "overall_status_by_error_metrics": overall,
            "metrics": metric_comparisons,
        }
    return comparisons
