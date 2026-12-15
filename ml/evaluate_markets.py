"""Read-only chronological evaluation of the existing XGBoost model."""

import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from xgboost.core import XGBoostError

from ml.data_collection.stock_data import StockDataError, get_historical_data
from ml.feature_engineering.feature_pipeline import build_feature_dataset
from ml.preprocessing.data_cleaning import clean_stock_data
from ml.preprocessing.data_validation import DataValidationError
from ml.training.metrics import compare_to_baseline, evaluate_predictions
from ml.feature_engineering.price_features import convert_return_to_price


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "ml" / "artifacts" / "xgboost" / "xgboost_return_model.json"
FEATURE_COLUMNS_PATH = PROJECT_ROOT / "ml" / "artifacts" / "xgboost" / "feature_columns.json"


def market_for_ticker(ticker: str) -> str:
    return "INDIA" if ticker.upper().endswith((".NS", ".BO")) else "US"


def evaluate_ticker(
    saved_model: XGBRegressor,
    feature_columns: list[str],
    ticker: str,
) -> dict | None:
    raw = get_historical_data(
        ticker,
        date.today() - timedelta(days=730),
        date.today() + timedelta(days=1),
    )
    clean = clean_stock_data(raw)
    features = build_feature_dataset(clean, drop_incomplete=False)
    required = feature_columns + [
        "Target_Next_Day_Close",
        "Target_Next_Day_Return",
        "Target_Next_Day_Date",
    ]
    complete = features.dropna(subset=required).copy()
    finite_rows = np.isfinite(complete[feature_columns].to_numpy(dtype=float)).all(axis=1)
    finite_rows &= np.isfinite(
        complete[["Target_Next_Day_Close", "Target_Next_Day_Return"]].to_numpy(
            dtype=float
        )
    ).all(axis=1)
    complete = complete.loc[finite_rows]
    if len(complete) < 20:
        return None

    test_size = max(5, int(len(complete) * 0.2))
    test = complete.iloc[-test_size:]
    predicted_returns = np.asarray(saved_model.predict(test[feature_columns]), dtype=float)
    valid_predictions = np.isfinite(predicted_returns)
    test = test.loc[valid_predictions]
    predicted_returns = predicted_returns[valid_predictions]
    if len(test) < 2:
        return None
    previous_closes = test["Close"].to_numpy(dtype=float)
    predicted_prices = np.asarray([
        convert_return_to_price(previous_close, predicted_return)
        for previous_close, predicted_return in zip(
            previous_closes,
            predicted_returns,
            strict=True,
        )
    ], dtype=float)
    actual_prices = test["Target_Next_Day_Close"].to_numpy(dtype=float)
    actual_returns = test["Target_Next_Day_Return"].to_numpy(dtype=float)
    baseline_returns = np.zeros(len(test), dtype=float)
    baseline_prices = previous_closes.copy()
    market = market_for_ticker(ticker)
    price_unit = "INR" if market == "INDIA" else "USD"

    return {
        "market": market,
        "ticker": ticker,
        "price_unit": price_unit,
        "test_start": str(pd.Timestamp(test["Target_Next_Day_Date"].iloc[0]).date()),
        "test_end": str(pd.Timestamp(test["Target_Next_Day_Date"].iloc[-1]).date()),
        "observations": len(test),
        "feature_dates": [value.date().isoformat() for value in test.index],
        "target_dates": [
            pd.Timestamp(value).date().isoformat()
            for value in test["Target_Next_Day_Date"]
        ],
        "actual_returns": actual_returns,
        "predicted_returns": predicted_returns,
        "baseline_returns": baseline_returns,
        "actual_prices": actual_prices,
        "predicted_prices": predicted_prices,
        "baseline_prices": baseline_prices,
    }


def structured_rows(evaluation: dict, evaluation_date: str) -> list[dict]:
    rows: list[dict] = []
    baseline_metrics = evaluate_predictions(
        evaluation["actual_returns"],
        evaluation["baseline_returns"],
        evaluation["actual_prices"],
        evaluation["baseline_prices"],
        price_unit=evaluation["price_unit"],
    )
    model_results = (
        (
            "XGBoost",
            evaluate_predictions(
                evaluation["actual_returns"],
                evaluation["predicted_returns"],
                evaluation["actual_prices"],
                evaluation["predicted_prices"],
                price_unit=evaluation["price_unit"],
            ),
        ),
        ("PreviousCloseBaseline", baseline_metrics),
    )
    for model_name, metrics in model_results:
        comparison = compare_to_baseline(metrics, baseline_metrics)
        for metric_space in ("closing_price", "daily_return"):
            space = metrics[metric_space]
            rows.append({
                "market": evaluation["market"],
                "ticker": evaluation["ticker"],
                "evaluation_date": evaluation_date,
                "metric_space": metric_space,
                "model_name": model_name,
                "split": "chronological_test",
                "test_start": evaluation["test_start"],
                "test_end": evaluation["test_end"],
                "observations": metrics["observations"],
                "excluded_observations": space["excluded_observations"],
                "mae": space["mae"],
                "rmse": space["rmse"],
                "r2": space["r2"],
                "mape_percent": space["mape_percent"],
                "mape_excluded_observations": space["mape_excluded_observations"],
                "mape_evaluated_observations": space["mape_evaluated_observations"],
                "unit": space["unit"],
                "baseline_comparison": json.dumps(
                    comparison[metric_space], allow_nan=False
                ),
                "improvement_status": (
                    "reference_baseline"
                    if model_name == "PreviousCloseBaseline"
                    else comparison[metric_space][
                        "overall_status_by_error_metrics"
                    ]
                ),
            })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tickers",
        nargs="+",
        default=[
            "RELIANCE.NS",
            "TCS.NS",
            "INFY.NS",
            "HDFCBANK.NS",
            "AAPL",
            "MSFT",
            "NVDA",
            "GOOGL",
        ],
    )
    parser.add_argument(
        "--output",
        default=str(PROJECT_ROOT / "ml" / "artifacts" / "evaluation"),
    )
    args = parser.parse_args()

    feature_columns = json.loads(FEATURE_COLUMNS_PATH.read_text(encoding="utf-8"))
    model = XGBRegressor()
    model.load_model(MODEL_PATH)

    evaluations = []
    failures = []
    evaluation_date = date.today().isoformat()
    for ticker in args.tickers:
        try:
            evaluation = evaluate_ticker(model, feature_columns, ticker.strip().upper())
            if evaluation is None:
                failures.append({
                    "ticker": ticker.strip().upper(),
                    "reason": "insufficient finite observations for chronological evaluation",
                })
            else:
                evaluations.append(evaluation)
        except (
            DataValidationError,
            StockDataError,
            OSError,
            ValueError,
            TypeError,
            KeyError,
            XGBoostError,
        ) as error:
            failures.append({
                "ticker": ticker.strip().upper(),
                "reason": f"{type(error).__name__}: {error}",
            })

    all_rows = []
    market_summaries = []
    ticker_reports = []
    market_groups = {"INDIA": [], "US": []}
    for evaluation in evaluations:
        all_rows.extend(structured_rows(evaluation, evaluation_date))
        market_groups[evaluation["market"]].append(evaluation)
        xgboost_metrics = evaluate_predictions(
            evaluation["actual_returns"],
            evaluation["predicted_returns"],
            evaluation["actual_prices"],
            evaluation["predicted_prices"],
            price_unit=evaluation["price_unit"],
        )
        baseline_metrics = evaluate_predictions(
            evaluation["actual_returns"],
            evaluation["baseline_returns"],
            evaluation["actual_prices"],
            evaluation["baseline_prices"],
            price_unit=evaluation["price_unit"],
        )
        ticker_reports.append({
            "market": evaluation["market"],
            "ticker": evaluation["ticker"],
            "price_unit": evaluation["price_unit"],
            "test_start": evaluation["test_start"],
            "test_end": evaluation["test_end"],
            "feature_dates": evaluation["feature_dates"],
            "target_dates": evaluation["target_dates"],
            "observations": evaluation["observations"],
            "xgboost": xgboost_metrics,
            "previous_close_baseline": baseline_metrics,
            "comparison": compare_to_baseline(xgboost_metrics, baseline_metrics),
        })

    for market, market_evaluations in market_groups.items():
        if not market_evaluations:
            continue
        actual_returns = np.concatenate([item["actual_returns"] for item in market_evaluations])
        predicted_returns = np.concatenate([item["predicted_returns"] for item in market_evaluations])
        baseline_returns = np.concatenate([item["baseline_returns"] for item in market_evaluations])
        actual_prices = np.concatenate([item["actual_prices"] for item in market_evaluations])
        predicted_prices = np.concatenate([item["predicted_prices"] for item in market_evaluations])
        baseline_prices = np.concatenate([item["baseline_prices"] for item in market_evaluations])
        for model_name, pred_returns, pred_prices in (
            ("XGBoost", predicted_returns, predicted_prices),
            ("PreviousCloseBaseline", baseline_returns, baseline_prices),
        ):
            metrics = evaluate_predictions(
                actual_returns,
                pred_returns,
                actual_prices,
                pred_prices,
                price_unit="INR" if market == "INDIA" else "USD",
            )
            market_baseline_metrics = evaluate_predictions(
                actual_returns,
                baseline_returns,
                actual_prices,
                baseline_prices,
                price_unit="INR" if market == "INDIA" else "USD",
            )
            comparison = compare_to_baseline(metrics, market_baseline_metrics)
            for metric_space in ("closing_price", "daily_return"):
                space = metrics[metric_space]
                metric_comparison = comparison[metric_space]
                all_rows.append({
                    "market": market,
                    "ticker": "MARKET_AGGREGATE",
                    "evaluation_date": evaluation_date,
                    "metric_space": metric_space,
                    "model_name": model_name,
                    "split": "chronological_test",
                    "test_start": min(item["test_start"] for item in market_evaluations),
                    "test_end": max(item["test_end"] for item in market_evaluations),
                    "observations": metrics["observations"],
                    "excluded_observations": space["excluded_observations"],
                    "mae": space["mae"],
                    "rmse": space["rmse"],
                    "r2": space["r2"],
                    "mape_percent": space["mape_percent"],
                    "mape_excluded_observations": space["mape_excluded_observations"],
                    "mape_evaluated_observations": space["mape_evaluated_observations"],
                    "unit": space["unit"],
                    "baseline_comparison": json.dumps(
                        metric_comparison, allow_nan=False
                    ),
                    "improvement_status": (
                        "reference_baseline"
                        if model_name == "PreviousCloseBaseline"
                        else metric_comparison[
                            "overall_status_by_error_metrics"
                        ]
                    ),
                })
                market_summaries.append({
                    "market": market,
                    "ticker_count": len(market_evaluations),
                    "model_name": model_name,
                    "metric_space": metric_space,
                    "metrics": space,
                    "baseline_metrics": market_baseline_metrics[metric_space],
                    "baseline_comparison": metric_comparison,
                })

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    payload = {
        "evaluation_date": evaluation_date,
        "evaluations": all_rows,
        "market_summaries": market_summaries,
        "ticker_reports": ticker_reports,
        "failures": failures,
    }
    (output / "market_evaluation.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    if all_rows:
        csv_path = output / "market_evaluation.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=all_rows[0].keys())
            writer.writeheader()
            writer.writerows(all_rows)

    print(json.dumps(payload, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
