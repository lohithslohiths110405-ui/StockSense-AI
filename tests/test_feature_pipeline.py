"""Focused tests for feature alignment and leakage prevention."""

import unittest

import pandas as pd
from ml.feature_engineering.feature_pipeline import TARGET_COLUMNS, build_feature_dataset
from ml.feature_engineering.price_features import convert_return_to_price
from ml.preprocessing.data_validation import DataValidationError


def _historical_frame(rows: int = 70) -> pd.DataFrame:
    index = pd.bdate_range("2024-01-02", periods=rows)
    close = pd.Series(range(100, 100 + rows), index=index, dtype=float)
    return pd.DataFrame(
        {
            "Open": close - 1,
            "High": close + 2,
            "Low": close - 2,
            "Close": close,
            "Adj Close": close,
            "Volume": pd.Series(range(1000, 1000 + rows), index=index, dtype=float),
        },
        index=index,
    )


class FeaturePipelineTests(unittest.TestCase):
    def test_target_uses_next_available_trading_session(self) -> None:
        data = _historical_frame()
        features = build_feature_dataset(data)
        first_date = features.index[0]
        next_date = data.index[data.index.get_loc(first_date) + 1]
        expected_return = (data.loc[next_date, "Close"] / data.loc[first_date, "Close"]) - 1
        self.assertEqual(features.loc[first_date, "Target_Next_Day_Close"], data.loc[next_date, "Close"])
        self.assertAlmostEqual(features.loc[first_date, "Target_Next_Day_Return"], expected_return)
        self.assertNotIn(first_date, [data.index[-1]])

    def test_future_row_change_does_not_change_prior_features(self) -> None:
        original = _historical_frame()
        changed = original.copy()
        changed.iloc[-1, changed.columns.get_loc("Close")] = 10_000
        changed.iloc[-1, changed.columns.get_loc("High")] = 10_002
        changed.iloc[-1, changed.columns.get_loc("Adj Close")] = 10_000

        original_features = build_feature_dataset(original, drop_incomplete=False)
        changed_features = build_feature_dataset(changed, drop_incomplete=False)
        feature_columns = [column for column in original_features if column not in TARGET_COLUMNS]
        prior_rows = original_features.index[:-1]
        pd.testing.assert_frame_equal(
            original_features.loc[prior_rows, feature_columns],
            changed_features.loc[prior_rows, feature_columns],
        )

    def test_targets_are_not_feature_columns(self) -> None:
        features = build_feature_dataset(_historical_frame())
        self.assertEqual(
            set(TARGET_COLUMNS),
            {"Target_Next_Day_Return", "Target_Next_Day_Close", "Target_Next_Day_Date"},
        )
        self.assertIn("Target_Next_Day_Return", features.columns)
        self.assertIn("Target_Next_Day_Close", features.columns)
        self.assertIn("Target_Next_Day_Date", features.columns)
        first_date = features.index[0]
        self.assertEqual(
            features.loc[first_date, "Target_Next_Day_Date"],
            features.index[features.index.get_loc(first_date) + 1],
        )

    def test_adj_close_alias_always_uses_unadjusted_close(self) -> None:
        data = _historical_frame()
        data["Adj Close"] = data["Close"] * 0.5
        features = build_feature_dataset(data, drop_incomplete=False)
        pd.testing.assert_series_equal(
            features["Adj Close"].rename("Close"),
            features["Close"],
        )

    def test_missing_close_is_rejected(self) -> None:
        data = _historical_frame().drop(columns=["Close"])
        with self.assertRaises(DataValidationError):
            build_feature_dataset(data)

    def test_return_to_price_conversion(self) -> None:
        self.assertEqual(convert_return_to_price(100.0, 0.01), 101.0)
        with self.assertRaises(ValueError):
            convert_return_to_price(0.0, 0.01)
        with self.assertRaises(ValueError):
            convert_return_to_price(100.0, float("inf"))


if __name__ == "__main__":
    unittest.main()
