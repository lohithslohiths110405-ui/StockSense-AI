"""Run ticker-isolated pooled and ticker-specific walk-forward evaluations."""

import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
from xgboost.core import XGBoostError

from ml.data_collection.stock_data import StockDataError, get_historical_data
from ml.feature_engineering.feature_pipeline import build_feature_dataset
from ml.preprocessing.data_cleaning import clean_stock_data
from ml.preprocessing.data_validation import DataValidationError
from ml.training.metrics import compare_to_baseline, evaluate_predictions
from ml.training.walk_forward import backtest_ticker


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TICKERS = (
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "AAPL",
    "MSFT",
    "NVDA",
    "GOOGL",
)


def market_for_ticker(ticker: str) -> str:
    return "INDIA" if ticker.upper().endswith((".NS", ".BO")) else "US"


def _market_metric_summaries(
    reports: list[dict[str, Any]],
    market: str,
) -> list[dict[str, Any]]:
    market_reports = [report for report in reports if report["market"] == market]
    summaries = []
    for model_key, model_name in (
        ("pooled_xgboost", "PooledXGBoost"),
        ("ticker_specific_xgboost", "TickerSpecificXGBoost"),
    ):
        records = [
            row
            for report in market_reports
            for row in report["observation_records"]
            if row[f"{model_key.removesuffix('_xgboost')}_predicted_return"] is not None
        ]
        if not records:
            continue
        actual_returns = np.asarray(
            [row["actual_return"] for row in records], dtype=float
        )
        actual_prices = np.asarray(
            [row["actual_close"] for row in records], dtype=float
        )
        previous_closes = np.asarray(
            [row["previous_close"] for row in records], dtype=float
        )
        predicted_returns = np.asarray([
            row[f"{model_key.removesuffix('_xgboost')}_predicted_return"]
            for row in records
        ], dtype=float)
        predicted_prices = previous_closes * (1 + predicted_returns)
        baseline = evaluate_predictions(
            actual_returns,
            np.zeros(len(records), dtype=float),
            actual_prices,
            previous_closes,
            price_unit="INR" if market == "INDIA" else "USD",
        )
        metrics = evaluate_predictions(
            actual_returns,
            predicted_returns,
            actual_prices,
            predicted_prices,
            price_unit="INR" if market == "INDIA" else "USD",
        )
        summaries.append({
            "market": market,
            "model_name": model_name,
            "observations": len(records),
            "ticker_count": len({report["ticker"] for report in market_reports}),
            "metrics": metrics,
            "previous_close_baseline": baseline,
            "baseline_comparison": compare_to_baseline(metrics, baseline),
        })

    common_records = [
        row
        for report in market_reports
        for row in report["observation_records"]
        if row["pooled_predicted_return"] is not None
        and row["ticker_specific_predicted_return"] is not None
    ]
    if common_records:
        actual_returns = np.asarray(
            [row["actual_return"] for row in common_records], dtype=float
        )
        actual_prices = np.asarray(
            [row["actual_close"] for row in common_records], dtype=float
        )
        previous_closes = np.asarray(
            [row["previous_close"] for row in common_records], dtype=float
        )
        pooled_returns = np.asarray(
            [row["pooled_predicted_return"] for row in common_records], dtype=float
        )
        specific_returns = np.asarray(
            [row["ticker_specific_predicted_return"] for row in common_records],
            dtype=float,
        )
        common_baseline = evaluate_predictions(
            actual_returns,
            np.zeros(len(common_records), dtype=float),
            actual_prices,
            previous_closes,
            price_unit="INR" if market == "INDIA" else "USD",
        )
        pooled_metrics = evaluate_predictions(
            actual_returns,
            pooled_returns,
            actual_prices,
            previous_closes * (1 + pooled_returns),
            price_unit="INR" if market == "INDIA" else "USD",
        )
        specific_metrics = evaluate_predictions(
            actual_returns,
            specific_returns,
            actual_prices,
            previous_closes * (1 + specific_returns),
            price_unit="INR" if market == "INDIA" else "USD",
        )
        summaries.append({
            "market": market,
            "model_name": "PooledVsTickerSpecificCommonDates",
            "observations": len(common_records),
            "pooled_metrics": pooled_metrics,
            "ticker_specific_metrics": specific_metrics,
            "previous_close_baseline": common_baseline,
            "pooled_vs_baseline": compare_to_baseline(
                pooled_metrics, common_baseline
            ),
            "ticker_specific_vs_baseline": compare_to_baseline(
                specific_metrics, common_baseline
            ),
        })
    return summaries


def _csv_rows(
    reports: list[dict[str, Any]],
    market_summaries: list[dict[str, Any]],
    evaluation_date: str,
) -> list[dict[str, Any]]:
    rows = []
    for report in reports:
        for model_key, model_name in (
            ("pooled_xgboost", "PooledXGBoost"),
            ("ticker_specific_xgboost", "TickerSpecificXGBoost"),
        ):
            model_report = report["models"][model_key]
            for model_type, payload in (
                ("model", model_report["metrics"]),
                ("previous_close_baseline", model_report["previous_close_baseline"]),
            ):
                if payload is None:
                    continue
                comparison = model_report["baseline_comparison"]
                for metric_space in ("closing_price", "daily_return"):
                    metric = payload[metric_space]
                    rows.append({
                        "evaluation_date": evaluation_date,
                        "market": report["market"],
                        "ticker": report["ticker"],
                        "model_name": (
                            model_name if model_type == "model" else "PreviousCloseBaseline"
                        ),
                        "metric_space": metric_space,
                        "split": "walk_forward",
                        "observations": metric["observations"],
                        "excluded_observations": metric["excluded_observations"],
                        "mae": metric["mae"],
                        "rmse": metric["rmse"],
                        "r2": metric["r2"],
                        "mape_percent": metric["mape_percent"],
                        "mape_excluded_observations": metric[
                            "mape_excluded_observations"
                        ],
                        "mape_evaluated_observations": metric[
                            "mape_evaluated_observations"
                        ],
                        "unit": metric["unit"],
                        "fold_count": model_report["fold_count"],
                        "failed_fold_count": model_report["failed_fold_count"],
                        "improvement_status": (
                            "reference_baseline"
                            if model_type == "previous_close_baseline"
                            else (
                                comparison[metric_space][
                                    "overall_status_by_error_metrics"
                                ]
                                if comparison is not None
                                else "unavailable"
                            )
                        ),
                    })
    for summary in market_summaries:
        if "metrics" not in summary:
            continue
        for model_name, payload, comparison in (
            (
                summary["model_name"],
                summary["metrics"],
                summary["baseline_comparison"],
            ),
            (
                "PreviousCloseBaseline",
                summary["previous_close_baseline"],
                summary["baseline_comparison"],
            ),
        ):
            for metric_space in ("closing_price", "daily_return"):
                metric = payload[metric_space]
                rows.append({
                    "evaluation_date": evaluation_date,
                    "market": summary["market"],
                    "ticker": "MARKET_AGGREGATE",
                    "model_name": model_name,
                    "metric_space": metric_space,
                    "split": "walk_forward",
                    "observations": metric["observations"],
                    "excluded_observations": metric["excluded_observations"],
                    "mae": metric["mae"],
                    "rmse": metric["rmse"],
                    "r2": metric["r2"],
                    "mape_percent": metric["mape_percent"],
                    "mape_excluded_observations": metric[
                        "mape_excluded_observations"
                    ],
                    "mape_evaluated_observations": metric[
                        "mape_evaluated_observations"
                    ],
                    "unit": metric["unit"],
                    "fold_count": None,
                    "failed_fold_count": None,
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
    parser.add_argument("--tickers", nargs="+", default=list(DEFAULT_TICKERS))
    parser.add_argument(
        "--start",
        default=(date.today() - timedelta(days=3 * 365)).isoformat(),
    )
    parser.add_argument("--end", default=(date.today() + timedelta(days=1)).isoformat())
    parser.add_argument(
        "--output",
        default=str(PROJECT_ROOT / "ml" / "artifacts" / "evaluation" / "walk_forward"),
    )
    parser.add_argument("--min-training-observations", type=int, default=100)
    parser.add_argument("--test-size", type=int, default=20)
    args = parser.parse_args()

    feature_sets = {}
    failures = []
    for value in dict.fromkeys(args.tickers):
        ticker = value.strip().upper()
        try:
            historical = get_historical_data(ticker, args.start, args.end)
            cleaned = clean_stock_data(historical)
            feature_sets[ticker] = build_feature_dataset(
                cleaned,
                drop_incomplete=False,
            )
        except (
            StockDataError,
            DataValidationError,
            OSError,
            ValueError,
            TypeError,
            KeyError,
        ) as error:
            failures.append({
                "ticker": ticker,
                "reason": f"{type(error).__name__}: {error}",
            })

    reports = []
    for ticker in feature_sets:
        try:
            reports.append(backtest_ticker(
                ticker,
                feature_sets,
                market=market_for_ticker(ticker),
                min_training_observations=args.min_training_observations,
                test_size=args.test_size,
            ))
        except (ValueError, TypeError, KeyError, XGBoostError) as error:
            failures.append({
                "ticker": ticker,
                "reason": f"{type(error).__name__}: {error}",
            })

    evaluation_date = date.today().isoformat()
    market_summaries = [
        summary
        for market in ("INDIA", "US")
        for summary in _market_metric_summaries(reports, market)
    ]
    all_records = [
        row
        for report in reports
        for row in report["observation_records"]
        if row["pooled_predicted_return"] is not None
        and row["ticker_specific_predicted_return"] is not None
    ]
    overall_return_comparison = None
    if all_records:
        actual_returns = np.asarray(
            [row["actual_return"] for row in all_records], dtype=float
        )
        actual_prices = np.asarray(
            [row["actual_close"] for row in all_records], dtype=float
        )
        previous_closes = np.asarray(
            [row["previous_close"] for row in all_records], dtype=float
        )
        pooled_returns = np.asarray(
            [row["pooled_predicted_return"] for row in all_records], dtype=float
        )
        specific_returns = np.asarray(
            [row["ticker_specific_predicted_return"] for row in all_records],
            dtype=float,
        )
        baseline = evaluate_predictions(
            actual_returns,
            np.zeros(len(all_records)),
            actual_prices,
            previous_closes,
        )
        pooled_metrics = evaluate_predictions(
            actual_returns,
            pooled_returns,
            actual_prices,
            previous_closes * (1 + pooled_returns),
        )
        specific_metrics = evaluate_predictions(
            actual_returns,
            specific_returns,
            actual_prices,
            previous_closes * (1 + specific_returns),
        )
        overall_return_comparison = {
            "metric_space": "daily_return",
            "observations": len(all_records),
            "pooled_vs_baseline": compare_to_baseline(pooled_metrics, baseline)[
                "daily_return"
            ],
            "ticker_specific_vs_baseline": compare_to_baseline(
                specific_metrics, baseline
            )["daily_return"],
            "pooled_metrics": pooled_metrics["daily_return"],
            "ticker_specific_metrics": specific_metrics["daily_return"],
            "baseline_metrics": baseline["daily_return"],
            "closing_price_aggregation": (
                "Not combined across INR and USD; consult per-market summaries."
            ),
        }

    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)
    payload = {
        "evaluation_date": evaluation_date,
        "methodology": {
            "minimum_training_observations": args.min_training_observations,
            "test_block_size": args.test_size,
            "training_window": "expanding",
            "split_order": "chronological; no shuffle",
            "target": "next available trading session",
            "price_source": "unadjusted Yahoo Finance Close",
            "production_model_artifacts_written": False,
        },
        "ticker_reports": reports,
        "market_summaries": market_summaries,
        "overall_return_comparison": overall_return_comparison,
        "failures": failures,
    }
    (output_path / "walk_forward_evaluation.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    rows = _csv_rows(reports, market_summaries, evaluation_date)
    if rows:
        with (output_path / "walk_forward_evaluation.csv").open(
            "w", newline="", encoding="utf-8"
        ) as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps({
        "evaluation_date": evaluation_date,
        "ticker_reports": [
            {
                "ticker": report["ticker"],
                "status": report["status"],
                "fold_count": report["fold_count"],
                "pooled_observations": report["models"]["pooled_xgboost"][
                    "testing_observations"
                ],
                "ticker_specific_observations": report["models"][
                    "ticker_specific_xgboost"
                ]["testing_observations"],
            }
            for report in reports
        ],
        "market_summaries": market_summaries,
        "overall_return_comparison": overall_return_comparison,
        "failures": failures,
        "report_directory": str(output_path),
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
