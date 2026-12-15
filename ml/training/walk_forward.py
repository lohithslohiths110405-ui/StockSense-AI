"""Leakage-safe pooled and ticker-specific walk-forward model evaluation."""

from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
import xgboost
from xgboost.core import XGBoostError

from ml.feature_engineering.price_features import convert_return_to_price
from ml.models.xgboost_model import DEFAULT_MODEL_CONFIG, create_xgboost_model
from ml.training.metrics import compare_to_baseline, evaluate_predictions


_TARGET_COLUMNS = {
    "Target_Next_Day_Return",
    "Target_Next_Day_Close",
    "Target_Next_Day_Date",
}
ModelFactory = Callable[[dict[str, Any]], Any]


def walk_forward_splits(
    data: pd.DataFrame,
    *,
    min_training_observations: int = 100,
    test_size: int = 20,
) -> list[tuple[pd.DataFrame, pd.DataFrame]]:
    """Create non-overlapping expanding training folds and future test blocks."""

    if min_training_observations < 2:
        raise ValueError("min_training_observations must be at least 2.")
    if test_size < 1:
        raise ValueError("test_size must be positive.")
    if data.index.has_duplicates or not data.index.is_monotonic_increasing:
        raise ValueError("Walk-forward data must have a unique chronological index.")

    folds = []
    test_start = min_training_observations
    while test_start < len(data):
        test_end = min(test_start + test_size, len(data))
        folds.append(
            (data.iloc[:test_start].copy(), data.iloc[test_start:test_end].copy())
        )
        test_start = test_end
    return folds


def _prepare_feature_frame(data: pd.DataFrame) -> tuple[pd.DataFrame, list[str], int, int]:
    if not isinstance(data.index, pd.DatetimeIndex):
        raise ValueError("Walk-forward feature data must use a DatetimeIndex.")
    data = data.copy()
    if data.index.tz is not None:
        data.index = data.index.tz_localize(None)
    data.index = data.index.normalize()
    if not data.index.is_monotonic_increasing:
        data = data.sort_index().copy()

    duplicate_count = int(data.index.duplicated(keep="first").sum())
    frame = data.loc[~data.index.duplicated(keep="first")].copy()
    required = {
        "Close",
        "Target_Next_Day_Return",
        "Target_Next_Day_Close",
    }
    missing_columns = required.difference(frame.columns)
    if missing_columns:
        raise ValueError(
            f"Missing walk-forward columns: {', '.join(sorted(missing_columns))}."
        )

    if "Target_Next_Day_Date" not in frame.columns:
        frame["Target_Next_Day_Date"] = pd.Series(
            frame.index, index=frame.index
        ).shift(-1)
    frame["Target_Next_Day_Date"] = pd.to_datetime(
        frame["Target_Next_Day_Date"], errors="coerce"
    )
    if frame["Target_Next_Day_Date"].dt.tz is not None:
        frame["Target_Next_Day_Date"] = frame[
            "Target_Next_Day_Date"
        ].dt.tz_localize(None)
    frame["Target_Next_Day_Date"] = frame["Target_Next_Day_Date"].dt.normalize()
    feature_columns = [
        column for column in frame.columns if column not in _TARGET_COLUMNS
    ]
    non_numeric = [
        column
        for column in feature_columns
        if not pd.api.types.is_numeric_dtype(frame[column])
    ]
    if non_numeric:
        raise ValueError(
            f"Walk-forward features must be numeric: {', '.join(non_numeric)}."
        )
    if not feature_columns:
        raise ValueError("No walk-forward feature columns are available.")

    numeric_columns = feature_columns + [
        "Target_Next_Day_Return",
        "Target_Next_Day_Close",
    ]
    valid = frame[numeric_columns].notna().all(axis=1)
    valid &= frame["Target_Next_Day_Date"].notna()
    valid &= np.isfinite(frame[numeric_columns].to_numpy(dtype=float)).all(axis=1)
    valid &= frame["Close"].gt(0) & frame["Target_Next_Day_Close"].gt(0)
    target_dates = pd.Series(frame["Target_Next_Day_Date"], index=frame.index)
    feature_dates = pd.Series(frame.index, index=frame.index)
    valid &= target_dates.gt(feature_dates)
    missing_count = int(len(frame) - valid.sum())
    return frame.loc[valid].copy(), feature_columns, duplicate_count, missing_count


def _evaluate_predictions(
    actual_by_date: Mapping[pd.Timestamp, dict[str, Any]],
    predictions: Mapping[pd.Timestamp, float],
    *,
    price_unit: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[pd.Timestamp]]:
    dates = sorted(set(actual_by_date).intersection(predictions))
    actual = [actual_by_date[index] for index in dates]
    returns = np.asarray([row["actual_return"] for row in actual], dtype=float)
    actual_prices = np.asarray([row["actual_close"] for row in actual], dtype=float)
    predicted_returns = np.asarray([predictions[index] for index in dates], dtype=float)
    previous_closes = np.asarray([row["previous_close"] for row in actual], dtype=float)
    predicted_prices = np.asarray([
        convert_return_to_price(close, predicted_return)
        for close, predicted_return in zip(
            previous_closes, predicted_returns, strict=True
        )
    ])
    baseline_metrics = evaluate_predictions(
        returns,
        np.zeros(len(dates), dtype=float),
        actual_prices,
        previous_closes,
        price_unit=price_unit,
    )
    model_metrics = evaluate_predictions(
        returns,
        predicted_returns,
        actual_prices,
        predicted_prices,
        price_unit=price_unit,
    )
    return (
        model_metrics,
        baseline_metrics,
        compare_to_baseline(model_metrics, baseline_metrics),
        dates,
    )


def _fold_statistics(fold_metrics: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    average: dict[str, Any] = {}
    variation: dict[str, Any] = {}
    for metric_space in ("closing_price", "daily_return"):
        average[metric_space] = {}
        variation[metric_space] = {}
        for metric in ("mae", "rmse", "r2", "mape_percent"):
            values = np.asarray([
                result["metrics"][metric_space][metric]
                for result in fold_metrics
                if result["metrics"][metric_space][metric] is not None
                and np.isfinite(result["metrics"][metric_space][metric])
            ], dtype=float)
            average[metric_space][metric] = (
                float(np.mean(values)) if values.size else None
            )
            variation[metric_space][metric] = (
                float(np.std(values)) if values.size else None
            )
    return average, variation


def backtest_ticker(
    ticker: str,
    feature_sets: Mapping[str, pd.DataFrame],
    *,
    market: str,
    min_training_observations: int = 100,
    test_size: int = 20,
    model_config: dict[str, Any] | None = None,
    model_factory: ModelFactory | None = None,
) -> dict[str, Any]:
    """Compare pooled, ticker-only, and previous-close forecasts on the same folds."""

    normalized_ticker = ticker.strip().upper()
    if normalized_ticker not in feature_sets:
        raise ValueError(f"No feature dataset is available for {normalized_ticker}.")

    prepared: dict[str, pd.DataFrame] = {}
    feature_columns: list[str] | None = None
    duplicate_counts: dict[str, int] = {}
    missing_counts: dict[str, int] = {}
    for symbol, source in feature_sets.items():
        frame, columns, duplicates, missing = _prepare_feature_frame(source)
        if feature_columns is None:
            feature_columns = columns
        elif columns != feature_columns:
            raise ValueError("All ticker datasets must use identical ordered features.")
        prepared[symbol.strip().upper()] = frame
        duplicate_counts[symbol.strip().upper()] = duplicates
        missing_counts[symbol.strip().upper()] = missing

    ticker_frame = prepared[normalized_ticker]
    folds = walk_forward_splits(
        ticker_frame,
        min_training_observations=min_training_observations,
        test_size=test_size,
    )
    config = {**DEFAULT_MODEL_CONFIG, **(model_config or {})}
    factory = model_factory or create_xgboost_model
    price_unit = "INR" if market.upper() == "INDIA" else "USD"
    actual_by_date: dict[pd.Timestamp, dict[str, Any]] = {}
    predictions: dict[str, dict[pd.Timestamp, float]] = {
        "pooled_xgboost": {},
        "ticker_specific_xgboost": {},
    }
    fold_reports: dict[str, list[dict[str, Any]]] = {
        "pooled_xgboost": [],
        "ticker_specific_xgboost": [],
    }
    failed_folds: list[dict[str, Any]] = []
    training_observations: dict[str, list[int]] = {
        "pooled_xgboost": [],
        "ticker_specific_xgboost": [],
    }
    training_periods: dict[str, list[tuple[str, str]]] = {
        "pooled_xgboost": [],
        "ticker_specific_xgboost": [],
    }
    invalid_prediction_counts = {
        "pooled_xgboost": 0,
        "ticker_specific_xgboost": 0,
    }
    eligible_test_observations = 0

    for fold_number, (ticker_train, test) in enumerate(folds, start=1):
        test_start = test.index[0]
        test_records = {
            index: {
                "feature_date": index.date().isoformat(),
                "target_date": pd.Timestamp(row["Target_Next_Day_Date"]).date().isoformat(),
                "actual_return": float(row["Target_Next_Day_Return"]),
                "actual_close": float(row["Target_Next_Day_Close"]),
                "previous_close": float(row["Close"]),
            }
            for index, row in test.iterrows()
        }
        actual_by_date.update(test_records)
        eligible_test_observations += len(test_records)

        information_cutoff = pd.Timestamp(test_start.date())
        pooled_parts = [
            frame.loc[
                (frame.index < test_start)
                & (frame["Target_Next_Day_Date"] <= information_cutoff)
            ]
            for frame in prepared.values()
        ]
        ticker_train = ticker_train.loc[
            ticker_train["Target_Next_Day_Date"] <= information_cutoff
        ]
        pooled_train = pd.concat(pooled_parts).sort_index()
        training_windows = {
            "pooled_xgboost": pooled_train,
            "ticker_specific_xgboost": ticker_train,
        }
        for model_name, train in training_windows.items():
            if len(train) < min_training_observations:
                failed_folds.append({
                    "fold": fold_number,
                    "model": model_name,
                    "reason": "insufficient training observations",
                    "training_observations": len(train),
                })
                continue
            try:
                model = factory(dict(config))
                model.fit(
                    train[feature_columns],
                    train["Target_Next_Day_Return"],
                )
                predicted = np.asarray(
                    model.predict(test[feature_columns]),
                    dtype=float,
                )
                if predicted.shape != (len(test),):
                    raise ValueError("Model returned an unexpected prediction shape.")
                valid_predictions = np.isfinite(predicted) & (predicted > -1)
                invalid_prediction_counts[model_name] += int(
                    len(predicted) - np.count_nonzero(valid_predictions)
                )
                if not valid_predictions.any():
                    raise ValueError("Model returned no finite valid predictions.")
                predicted = predicted[valid_predictions]
                test_indexes = test.index[valid_predictions]
                for index, value in zip(test_indexes, predicted, strict=True):
                    convert_return_to_price(
                        float(test.loc[index, "Close"]),
                        float(value),
                    )
                fold_predictions = {
                    index: float(value)
                    for index, value in zip(
                        test_indexes,
                        predicted,
                        strict=True,
                    )
                }
                metrics, baseline_metrics, comparison, fold_dates = _evaluate_predictions(
                    test_records,
                    fold_predictions,
                    price_unit=price_unit,
                )
                if not fold_dates:
                    raise ValueError("Fold produced no valid evaluation observations.")
                predictions[model_name].update(fold_predictions)
                training_observations[model_name].append(len(train))
                training_periods[model_name].append(
                    (train.index[0].date().isoformat(), train.index[-1].date().isoformat())
                )
                fold_reports[model_name].append({
                    "fold": fold_number,
                    "training_observations": len(train),
                    "training_start": train.index[0].date().isoformat(),
                    "training_end": train.index[-1].date().isoformat(),
                    "training_completed_at_utc": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "test_start": test_records[fold_dates[0]]["target_date"],
                    "test_end": test_records[fold_dates[-1]]["target_date"],
                    "observations": len(fold_dates),
                    "metrics": metrics,
                    "previous_close_baseline": baseline_metrics,
                    "baseline_comparison": comparison,
                })
            except (
                XGBoostError,
                ValueError,
                TypeError,
                KeyError,
                FloatingPointError,
            ) as error:
                failed_folds.append({
                    "fold": fold_number,
                    "model": model_name,
                    "reason": f"{type(error).__name__}: {error}",
                    "training_observations": len(train),
                })

    model_reports: dict[str, Any] = {}
    for model_name, model_predictions in predictions.items():
        if model_predictions:
            metrics, baseline_metrics, comparison, scored_dates = _evaluate_predictions(
                actual_by_date,
                model_predictions,
                price_unit=price_unit,
            )
        else:
            metrics = None
            baseline_metrics = None
            comparison = None
            scored_dates = []
        average, variation = _fold_statistics(fold_reports[model_name])
        windows = training_observations[model_name]
        periods = training_periods[model_name]
        model_reports[model_name] = {
            "status": "evaluated" if metrics is not None else "insufficient_or_failed",
            "metrics": metrics,
            "previous_close_baseline": baseline_metrics,
            "baseline_comparison": comparison,
            "training_observations": {
                "minimum": min(windows) if windows else None,
                "maximum": max(windows) if windows else None,
                "mean": float(np.mean(windows)) if windows else None,
            },
            "training_period": {
                "start": min((period[0] for period in periods), default=None),
                "end": max((period[1] for period in periods), default=None),
            },
            "testing_observations": len(scored_dates),
            "excluded_invalid_predictions": invalid_prediction_counts[model_name],
            "testing_period": {
                "start": min(
                    (actual_by_date[index]["target_date"] for index in scored_dates),
                    default=None,
                ),
                "end": max(
                    (actual_by_date[index]["target_date"] for index in scored_dates),
                    default=None,
                ),
            },
            "fold_count": len(folds),
            "successful_fold_count": len(fold_reports[model_name]),
            "failed_fold_count": sum(
                failure["model"] == model_name for failure in failed_folds
            ),
            "average_fold_metrics": average,
            "fold_metric_variation_std": variation,
            "fold_metrics": fold_reports[model_name],
            "model_metadata": {
                "ticker": normalized_ticker if model_name == "ticker_specific_xgboost" else None,
                "market": market.upper(),
                "model_version": xgboost.__version__,
                "evaluation_generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "feature_names": feature_columns,
                "model_config": config,
            },
        }

    common_dates = sorted(
        set(predictions["pooled_xgboost"])
        .intersection(predictions["ticker_specific_xgboost"])
    )
    if common_dates:
        pooled_common, baseline_common, pooled_comparison, _ = _evaluate_predictions(
            actual_by_date,
            {index: predictions["pooled_xgboost"][index] for index in common_dates},
            price_unit=price_unit,
        )
        specific_common, _, specific_comparison, _ = _evaluate_predictions(
            actual_by_date,
            {
                index: predictions["ticker_specific_xgboost"][index]
                for index in common_dates
            },
            price_unit=price_unit,
        )
        pooled_ticker_comparison = {
            "common_observations": len(common_dates),
            "test_start": actual_by_date[common_dates[0]]["target_date"],
            "test_end": actual_by_date[common_dates[-1]]["target_date"],
            "pooled_metrics": pooled_common,
            "ticker_specific_metrics": specific_common,
            "previous_close_baseline": baseline_common,
            "pooled_vs_previous_close": pooled_comparison,
            "ticker_specific_vs_previous_close": specific_comparison,
        }
    else:
        pooled_ticker_comparison = {
            "common_observations": 0,
            "status": "no shared successful prediction dates",
        }

    observation_records = []
    for index, actual in sorted(actual_by_date.items()):
        observation_records.append({
            **actual,
            "pooled_predicted_return": predictions["pooled_xgboost"].get(index),
            "ticker_specific_predicted_return": predictions[
                "ticker_specific_xgboost"
            ].get(index),
        })

    return {
        "ticker": normalized_ticker,
        "market": market.upper(),
        "price_unit": price_unit,
        "status": "evaluated" if folds else "insufficient_history",
        "minimum_training_observations": min_training_observations,
        "test_block_size": test_size,
        "fold_count": len(folds),
        "eligible_test_observations": eligible_test_observations,
        "incomplete_observations_excluded": missing_counts[normalized_ticker],
        "duplicate_observations_removed": duplicate_counts[normalized_ticker],
        "models": model_reports,
        "pooled_vs_ticker_specific": pooled_ticker_comparison,
        "observation_records": observation_records,
        "failed_folds": failed_folds,
        "feature_names": feature_columns,
    }
