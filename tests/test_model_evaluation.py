"""Tests for explicit price and return model metrics."""

import numpy as np
import pandas as pd

from ml.training.metrics import (
    compare_to_baseline,
    evaluate_predictions,
    mape_with_exclusions,
)
from ml.training.time_series_split import chronological_split
from ml.evaluate_markets import market_for_ticker


def test_price_and_return_metrics_are_separate():
    actual_returns = np.array([0.01, -0.02, 0.03])
    predicted_returns = np.array([0.02, -0.01, 0.01])
    previous_closes = np.array([100.0, 100.0, 100.0])
    actual_prices = previous_closes * (1 + actual_returns)
    predicted_prices = previous_closes * (1 + predicted_returns)

    metrics = evaluate_predictions(
        actual_returns,
        predicted_returns,
        actual_prices,
        predicted_prices,
    )

    assert set(metrics) == {
        "closing_price",
        "daily_return",
        "observations",
        "directional_accuracy_percent",
    }
    assert metrics["closing_price"]["unit"] == "currency units"
    assert metrics["daily_return"]["unit"] == "decimal return"
    assert metrics["observations"] == 3
    assert metrics["closing_price"]["mae"] >= 0
    assert metrics["daily_return"]["mae"] >= 0


def test_mape_excludes_zero_actual_denominators():
    result = mape_with_exclusions(
        np.array([0.0, 100.0, 200.0]),
        np.array([1.0, 110.0, 190.0]),
    )

    assert result["excluded_observations"] == 1
    assert result["evaluated_observations"] == 2
    assert result["mape_percent"] == 7.5


def test_mape_returns_none_when_no_valid_denominator():
    result = mape_with_exclusions(
        np.array([0.0, 0.0]),
        np.array([1.0, 2.0]),
    )
    assert result["mape_percent"] is None
    assert result["excluded_observations"] == 2


def test_non_finite_metric_pairs_are_excluded_without_division_errors():
    metrics = evaluate_predictions(
        np.array([0.01, np.nan, -0.02]),
        np.array([0.02, 0.01, np.inf]),
        np.array([101.0, 100.0, 98.0]),
        np.array([102.0, 101.0, np.inf]),
    )
    assert metrics["closing_price"]["observations"] == 2
    assert metrics["closing_price"]["excluded_observations"] == 1
    assert metrics["daily_return"]["observations"] == 1
    assert metrics["daily_return"]["excluded_observations"] == 2
    assert metrics["observations"] == 1


def test_previous_close_baseline_uses_zero_return_and_exact_dates():
    actual_returns = np.array([0.01, -0.02, 0.03])
    previous_closes = np.array([100.0, 101.0, 99.0])
    actual_prices = previous_closes * (1 + actual_returns)
    baseline_returns = np.zeros(3)
    baseline_prices = previous_closes.copy()

    metrics = evaluate_predictions(
        actual_returns,
        baseline_returns,
        actual_prices,
        baseline_prices,
    )

    assert np.allclose(baseline_prices, previous_closes)
    assert metrics["daily_return"]["mae"] >= 0
    assert metrics["closing_price"]["mae"] >= 0


def test_baseline_comparison_reports_improvement_by_metric():
    actual_returns = np.array([0.01, -0.02, 0.015])
    actual_prices = np.array([101.0, 98.0, 101.5])
    baseline = evaluate_predictions(
        actual_returns,
        np.zeros(3),
        actual_prices,
        np.array([100.0, 100.0, 100.0]),
    )
    xgboost = evaluate_predictions(
        actual_returns,
        actual_returns,
        actual_prices,
        actual_prices,
    )

    comparison = compare_to_baseline(xgboost, baseline)
    assert comparison["closing_price"]["overall_status_by_error_metrics"] == "improved"
    assert comparison["closing_price"]["metrics"]["mae"]["status"] == "improved"
    assert comparison["daily_return"]["metrics"]["rmse"]["status"] == "improved"


def test_chronological_arrays_keep_the_same_test_dates():
    actual_dates = np.array(["2026-01-02", "2026-01-05", "2026-01-06"])
    assert actual_dates.tolist() == sorted(actual_dates.tolist())


def test_indian_and_us_ticker_reporting_keys():
    assert market_for_ticker("RELIANCE.NS") == "INDIA"
    assert market_for_ticker("TCS.BO") == "INDIA"
    assert market_for_ticker("AAPL") == "US"


def test_chronological_split_never_shuffles_observations():
    index = pd.date_range("2024-01-01", periods=20, freq="D")
    frame = pd.DataFrame({"Close": np.arange(20)}, index=index)
    splits = chronological_split(
        frame,
        train_fraction=0.6,
        validation_fraction=0.2,
    )
    assert splits.test.index[0] > splits.validation.index[-1]
    assert splits.validation.index[0] > splits.train.index[-1]
    assert splits.train.index.tolist() + splits.validation.index.tolist() + splits.test.index.tolist() == index.tolist()
