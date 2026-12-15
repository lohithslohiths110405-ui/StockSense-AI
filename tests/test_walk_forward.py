"""Tests for chronological pooled and ticker-specific model backtesting."""

import numpy as np
import pandas as pd

from ml.training.walk_forward import backtest_ticker, walk_forward_splits


def _features(rows: int, return_value: float) -> pd.DataFrame:
    index = pd.bdate_range("2025-01-02", periods=rows)
    close = np.arange(rows, dtype=float) + 100
    returns = np.full(rows, return_value, dtype=float)
    return pd.DataFrame(
        {
            "Close": close,
            "Feature": np.arange(rows, dtype=float),
            "Target_Next_Day_Return": returns,
            "Target_Next_Day_Close": close * (1 + returns),
            "Target_Next_Day_Date": pd.Series(index, index=index).shift(-1),
        },
        index=index,
    )


class _MeanModel:
    def __init__(self, config, fitted_models):
        self.config = config
        self.fitted_models = fitted_models

    def fit(self, features, targets):
        self.mean_return = float(targets.mean())
        self.training_index = features.index.copy()
        self.fitted_models.append(self)
        return self

    def predict(self, features):
        return np.full(len(features), self.mean_return)


def _factory_for(fitted_models):
    return lambda config: _MeanModel(config, fitted_models)


def test_walk_forward_splits_expand_chronologically_without_overlap():
    data = _features(14, 0.01)
    folds = walk_forward_splits(
        data,
        min_training_observations=5,
        test_size=3,
    )

    assert [len(train) for train, _ in folds] == [5, 8, 11]
    assert [len(test) for _, test in folds] == [3, 3, 3]
    assert all(train.index[-1] < test.index[0] for train, test in folds)
    assert folds[0][1].index[-1] < folds[1][1].index[0]


def test_models_train_only_on_data_available_before_each_test_block():
    fitted_models = []
    features = {
        "AAA": _features(18, 0.01),
        "BBB": _features(18, -0.01),
    }

    result = backtest_ticker(
        "AAA",
        features,
        market="US",
        min_training_observations=5,
        test_size=4,
        model_factory=_factory_for(fitted_models),
    )

    assert fitted_models
    trading_dates = pd.bdate_range("2025-01-02", periods=18)
    for model_number, fitted in enumerate(fitted_models):
        fold_number = model_number // 2
        test_start = trading_dates[5 + fold_number * 4]
        assert fitted.training_index.max() < test_start
    assert result["models"]["pooled_xgboost"]["status"] == "evaluated"


def test_training_excludes_rows_whose_target_was_not_yet_observed():
    fitted_models = []
    features = {
        "AAA": _features(18, 0.01),
        "BBB": _features(18, -0.01),
    }
    future_target_row = features["AAA"].index[2]
    features["AAA"].loc[future_target_row, "Target_Next_Day_Date"] = pd.Timestamp(
        "2025-02-03"
    )
    features["BBB"].loc[future_target_row, "Target_Next_Day_Date"] = pd.Timestamp(
        "2025-02-03"
    )

    backtest_ticker(
        "AAA",
        features,
        market="US",
        min_training_observations=5,
        test_size=4,
        model_factory=_factory_for(fitted_models),
    )

    first_fold_models = fitted_models[:2]
    assert first_fold_models
    assert all(future_target_row not in model.training_index for model in first_fold_models)


def test_ticker_specific_fit_isolated_from_other_tickers():
    fitted_models = []
    result = backtest_ticker(
        "AAA",
        {
            "AAA": _features(15, 0.02),
            "BBB": _features(15, -0.02),
        },
        market="US",
        min_training_observations=5,
        test_size=5,
        model_factory=_factory_for(fitted_models),
    )

    ticker_specific_models = [
        model for model in fitted_models if model.mean_return > 0
    ]
    assert result["models"]["ticker_specific_xgboost"]["status"] == "evaluated"
    assert ticker_specific_models
    assert all(model.mean_return > 0 for model in ticker_specific_models)
    assert result["pooled_vs_ticker_specific"]["common_observations"] > 0


def test_insufficient_history_is_reported_without_fitting_models():
    fitted_models = []
    result = backtest_ticker(
        "AAA",
        {"AAA": _features(8, 0.01)},
        market="INDIA",
        min_training_observations=10,
        model_factory=_factory_for(fitted_models),
    )

    assert result["status"] == "insufficient_history"
    assert not fitted_models
    assert result["fold_count"] == 0


def test_fold_and_baseline_metrics_use_the_same_model_observations():
    fitted_models = []
    result = backtest_ticker(
        "AAA",
        {"AAA": _features(18, 0.01)},
        market="US",
        min_training_observations=5,
        test_size=4,
        model_factory=_factory_for(fitted_models),
    )
    model_report = result["models"]["ticker_specific_xgboost"]

    assert model_report["testing_observations"] == 12
    assert model_report["fold_count"] == 3
    assert model_report["failed_fold_count"] == 0
    assert model_report["baseline_comparison"]["closing_price"]["metrics"]["mae"][
        "baseline"
    ] is not None
    assert len(model_report["average_fold_metrics"]["daily_return"]) == 4
    assert "model_config" in model_report["model_metadata"]


def test_duplicate_and_missing_observations_are_counted_and_removed():
    data = _features(12, 0.01)
    data.iloc[3, data.columns.get_loc("Feature")] = np.nan
    duplicated = pd.concat([data, data.iloc[[4]]]).sort_index()

    result = backtest_ticker(
        "AAA",
        {"AAA": duplicated},
        market="US",
        min_training_observations=5,
        test_size=3,
        model_factory=_factory_for([]),
    )

    assert result["duplicate_observations_removed"] == 1
    assert result["incomplete_observations_excluded"] == 2


def test_failed_folds_are_reported_without_fabricated_scores():
    class FailedModel:
        def __init__(self, config):
            pass

        def fit(self, features, targets):
            raise ValueError("synthetic training failure")

    result = backtest_ticker(
        "AAA",
        {"AAA": _features(14, 0.01)},
        market="US",
        min_training_observations=5,
        test_size=3,
        model_factory=FailedModel,
    )

    assert result["failed_folds"]
    assert result["models"]["pooled_xgboost"]["failed_fold_count"] == 3
    assert result["models"]["pooled_xgboost"]["metrics"] is None


def test_walk_forward_results_are_reproducible_with_deterministic_factory():
    first = backtest_ticker(
        "AAA",
        {"AAA": _features(14, 0.01)},
        market="US",
        min_training_observations=5,
        test_size=3,
        model_factory=_factory_for([]),
    )
    second = backtest_ticker(
        "AAA",
        {"AAA": _features(14, 0.01)},
        market="US",
        min_training_observations=5,
        test_size=3,
        model_factory=_factory_for([]),
    )

    assert (
        first["models"]["pooled_xgboost"]["metrics"]
        == second["models"]["pooled_xgboost"]["metrics"]
    )
