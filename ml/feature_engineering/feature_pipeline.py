"""Reusable feature-pipeline orchestration."""

from collections.abc import Iterable

import pandas as pd

from ml.preprocessing.data_validation import DataValidationError, validate_stock_data
from ml.feature_engineering.price_features import add_price_features
from ml.feature_engineering.technical_indicators import add_technical_indicators


TARGET_COLUMNS = (
    "Target_Next_Day_Return",
    "Target_Next_Day_Close",
    "Target_Next_Day_Date",
)


def build_feature_dataset(
    data: pd.DataFrame,
    *,
    drop_incomplete: bool = True,
    exclude_columns: Iterable[str] = (),
) -> pd.DataFrame:
    """Build causal features and next-session targets from cleaned OHLCV data.

    By default, rows lacking a complete rolling/lagged feature or next-session
    target are removed. This removes indicator warm-up rows and the final row;
    it never fills values or adds missing trading sessions.
    """

    report = validate_stock_data(data)
    if report.errors:
        raise DataValidationError("; ".join(report.errors))
    if "Close" not in data.columns:
        raise DataValidationError("Unadjusted Close is required.")

    result = data.copy()
    result["Adj Close"] = result["Close"].copy()

    result = add_technical_indicators(result)
    result = add_price_features(result)
    result["Target_Next_Day_Date"] = pd.Series(
        result.index, index=result.index
    ).shift(-1)
    excluded = set(exclude_columns)
    unknown_columns = excluded.difference(result.columns)
    if unknown_columns:
        raise ValueError(f"Unknown columns to exclude: {', '.join(sorted(unknown_columns))}.")
    if excluded:
        result = result.drop(columns=sorted(excluded))

    if drop_incomplete:
        feature_columns = [
            column for column in result.columns if column not in TARGET_COLUMNS
        ]
        result = result.dropna(subset=feature_columns + list(TARGET_COLUMNS))
    return result
