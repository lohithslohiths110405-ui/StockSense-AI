"""Train and evaluate XGBoost on a processed feature dataset."""

import argparse
from datetime import date
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import csv

from ml.models.xgboost_model import DEFAULT_MODEL_CONFIG, create_xgboost_model
from ml.training.model_evaluation import save_evaluation_plots
from ml.training.metrics import compare_to_baseline, evaluate_predictions
from ml.training.time_series_split import chronological_split, expanding_validation_windows
from ml.feature_engineering.price_features import convert_return_to_price
from ml.feature_engineering.feature_pipeline import TARGET_COLUMNS


NON_FEATURE_COLUMNS = set(TARGET_COLUMNS)


def _structured_metric_rows(
    *,
    market: str,
    ticker: str,
    test_dates: list[str],
    model_name: str,
    split: str,
    metric_payload: dict[str, Any],
    evaluation_date: str,
    baseline_comparison: dict[str, Any],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for metric_space in ("closing_price", "daily_return"):
        metrics = metric_payload[metric_space]
        rows.append({
            "market": market,
            "ticker": ticker,
            "evaluation_date": evaluation_date,
            "metric_space": metric_space,
            "model_name": model_name,
            "split": split,
            "test_start": test_dates[0],
            "test_end": test_dates[-1],
            "observations": metric_payload["observations"],
            "excluded_observations": metrics["excluded_observations"],
            "mae": metrics["mae"],
            "rmse": metrics["rmse"],
            "r2": metrics["r2"],
            "mape_percent": metrics["mape_percent"],
            "mape_excluded_observations": metrics["mape_excluded_observations"],
            "mape_evaluated_observations": metrics["mape_evaluated_observations"],
            "unit": metrics["unit"],
            "baseline_comparison": json.dumps(
                baseline_comparison[metric_space], allow_nan=False
            ),
            "improvement_status": (
                "reference_baseline"
                if model_name == "PreviousCloseBaseline"
                else baseline_comparison[metric_space][
                    "overall_status_by_error_metrics"
                ]
            ),
        })
    return rows


def _load_feature_data(path: str | Path) -> pd.DataFrame:
    data = pd.read_csv(path, index_col="Date", parse_dates=True)
    if data.empty:
        raise ValueError(f"Feature dataset is empty: {path}")
    if not data.index.is_monotonic_increasing or data.index.has_duplicates:
        raise ValueError("Feature data must have a unique chronological Date index.")
    if "Close" not in data.columns:
        raise ValueError("Unadjusted Close column is required.")
    if not pd.api.types.is_numeric_dtype(data["Close"]):
        raise ValueError("Close must be numeric.")
    if (
        data["Close"].isna().any()
        or (~np.isfinite(data["Close"].to_numpy(dtype=float))).any()
        or (data["Close"] <= 0).any()
    ):
        raise ValueError("Close must contain only finite positive values.")
    if "Adj Close" in data.columns:
        data["Adj Close"] = data["Close"].copy()
    if "Target_Next_Day_Date" not in data.columns:
        data["Target_Next_Day_Date"] = pd.Series(
            data.index, index=data.index
        ).shift(-1)
    data["Target_Next_Day_Date"] = pd.to_datetime(
        data["Target_Next_Day_Date"], errors="coerce"
    )
    return data


def _feature_columns(data: pd.DataFrame) -> list[str]:
    columns = [column for column in data.columns if column not in NON_FEATURE_COLUMNS]
    non_numeric = [column for column in columns if not pd.api.types.is_numeric_dtype(data[column])]
    if non_numeric:
        raise ValueError(f"Feature columns must be numeric: {', '.join(non_numeric)}.")
    if not columns:
        raise ValueError("No feature columns remain after excluding targets.")
    return columns


def _fit_predict(
    train_data: pd.DataFrame,
    prediction_data: pd.DataFrame,
    feature_columns: list[str],
    config: dict[str, Any],
) -> np.ndarray:
    model = create_xgboost_model(config)
    model.fit(train_data[feature_columns], train_data["Target_Next_Day_Return"])
    return model.predict(prediction_data[feature_columns])


def train_and_evaluate(
    feature_path: str | Path,
    output_directory: str | Path,
    *,
    train_fraction: float = 0.6,
    validation_fraction: float = 0.2,
    ticker: str | None = None,
    market: str | None = None,
) -> dict[str, Any]:
    """Run expanding validation, final test evaluation, and artifact saving."""

    data = _load_feature_data(feature_path)
    feature_columns = _feature_columns(data)
    required_columns = feature_columns + [
        "Target_Next_Day_Return",
        "Target_Next_Day_Close",
        "Target_Next_Day_Date",
    ]
    valid_rows = data[required_columns].notna().all(axis=1)
    valid_rows &= np.isfinite(data[feature_columns].to_numpy(dtype=float)).all(axis=1)
    valid_rows &= np.isfinite(
        data["Target_Next_Day_Return"].to_numpy(dtype=float)
    )
    valid_rows &= np.isfinite(data["Target_Next_Day_Close"].to_numpy(dtype=float))
    data = data.loc[valid_rows].copy()
    if data.empty:
        raise ValueError("No complete finite feature/target observations are available.")
    splits = chronological_split(
        data,
        train_fraction=train_fraction,
        validation_fraction=validation_fraction,
    )
    if len(splits.train) < 50 or len(splits.validation) < 10 or len(splits.test) < 10:
        raise ValueError("Insufficient data for reliable train, validation, and test splits.")

    config = dict(DEFAULT_MODEL_CONFIG)
    resolved_ticker = (ticker or "AAPL").upper()
    resolved_market = market or (
        "INDIA" if resolved_ticker.endswith((".NS", ".BO")) else "US"
    )
    price_unit = "INR" if resolved_market == "INDIA" else "USD"
    validation_windows = expanding_validation_windows(
        pd.concat([splits.train, splits.validation]),
        initial_train_size=len(splits.train),
        validation_size=max(1, len(splits.validation) // 3),
        step_size=max(1, len(splits.validation) // 3),
    )
    validation_metrics: list[dict[str, Any]] = []
    for window_train, window_validation in validation_windows:
        predictions = _fit_predict(window_train, window_validation, feature_columns, config)
        predicted_prices = np.asarray([
            convert_return_to_price(close, predicted_return)
            for close, predicted_return in zip(
                window_validation["Close"].to_numpy(),
                predictions,
                strict=True,
            )
        ], dtype=float)
        metrics = evaluate_predictions(
            window_validation["Target_Next_Day_Return"].to_numpy(),
            predictions,
            window_validation["Target_Next_Day_Close"].to_numpy(),
            predicted_prices,
            price_unit=price_unit,
        )
        metrics.update(
            {
                "train_end": window_train.index[-1].isoformat(),
                "validation_start": window_validation.index[0].isoformat(),
                "validation_end": window_validation.index[-1].isoformat(),
            }
        )
        validation_metrics.append(metrics)

    train_validation = pd.concat([splits.train, splits.validation])
    model = create_xgboost_model(config)
    model.fit(train_validation[feature_columns], train_validation["Target_Next_Day_Return"])
    test_predictions = model.predict(splits.test[feature_columns])
    test_predicted_prices = np.asarray([
        convert_return_to_price(close, predicted_return)
        for close, predicted_return in zip(
            splits.test["Close"].to_numpy(),
            test_predictions,
            strict=True,
        )
    ], dtype=float)
    test_metrics = evaluate_predictions(
        splits.test["Target_Next_Day_Return"].to_numpy(),
        test_predictions,
        splits.test["Target_Next_Day_Close"].to_numpy(),
        test_predicted_prices,
        price_unit=price_unit,
    )

    baseline_returns = np.zeros(len(splits.test), dtype=float)
    baseline_prices = splits.test["Close"].to_numpy()
    baseline_metrics = evaluate_predictions(
        splits.test["Target_Next_Day_Return"].to_numpy(),
        baseline_returns,
        splits.test["Target_Next_Day_Close"].to_numpy(),
        baseline_prices,
        price_unit=price_unit,
    )
    baseline_comparison = compare_to_baseline(test_metrics, baseline_metrics)

    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)
    if (output_path / "xgboost_return_model.json").exists():
        raise ValueError(
            "Refusing to write into a directory containing a production model; "
            "use a separate candidate output directory."
        )
    model.save_model(output_path / "candidate_xgboost_return_model.json")
    (output_path / "candidate_feature_columns.json").write_text(
        json.dumps(feature_columns, indent=2), encoding="utf-8"
    )
    (output_path / "candidate_model_config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    metrics = {
        "evaluation_date": date.today().isoformat(),
        "feature_dataset": str(feature_path),
        "ticker": resolved_ticker,
        "market": resolved_market,
        "rows": {"total": len(data), "train": len(splits.train), "validation": len(splits.validation), "test": len(splits.test)},
        "test": {
            "xgboost": test_metrics,
            "zero_return_baseline": baseline_metrics,
            "comparison": baseline_comparison,
        },
        "walk_forward_validation": validation_metrics,
    }
    (output_path / "evaluation_metrics.json").write_text(
        json.dumps(metrics, indent=2, allow_nan=False), encoding="utf-8"
    )
    test_dates = [
        pd.Timestamp(target_date).date().isoformat()
        for target_date in splits.test["Target_Next_Day_Date"]
    ]
    structured_rows = []
    structured_rows.extend(_structured_metric_rows(
        market=resolved_market,
        ticker=resolved_ticker,
        test_dates=test_dates,
        model_name="XGBoost",
        split="test",
        metric_payload=test_metrics,
        evaluation_date=metrics["evaluation_date"],
        baseline_comparison=baseline_comparison,
    ))
    structured_rows.extend(_structured_metric_rows(
        market=resolved_market,
        ticker=resolved_ticker,
        test_dates=test_dates,
        model_name="PreviousCloseBaseline",
        split="test",
        metric_payload=baseline_metrics,
        evaluation_date=metrics["evaluation_date"],
        baseline_comparison=baseline_comparison,
    ))
    csv_path = output_path / "evaluation_metrics.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=structured_rows[0].keys())
        writer.writeheader()
        writer.writerows(structured_rows)
    save_evaluation_plots(
        splits.test.index,
        splits.test["Target_Next_Day_Close"].to_numpy(),
        test_predicted_prices,
        output_path,
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", default="artifacts/features/AAPL_features.csv")
    parser.add_argument("--output", default="ml/artifacts/evaluation/training")
    parser.add_argument("--ticker", default="AAPL")
    parser.add_argument("--market", choices=("INDIA", "US"), default=None)
    args = parser.parse_args()
    metrics = train_and_evaluate(
        args.features,
        args.output,
        ticker=args.ticker,
        market=args.market,
    )
    print(json.dumps(metrics["test"], indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
