"""Conservative cleaning for historical OHLCV records."""

import pandas as pd

from ml.preprocessing.data_validation import (
    DataValidationError,
    REQUIRED_COLUMNS,
    validate_stock_data,
)


def clean_stock_data(data: pd.DataFrame) -> pd.DataFrame:
    """Clean historical records without fabricating prices or trading sessions.

    Missing rows are removed only when a required OHLCV field is unavailable.
    No values are forward-filled or interpolated. Duplicate dates keep their
    first record, and absent trading sessions remain absent.
    """

    if not isinstance(data, pd.DataFrame):
        raise DataValidationError("Stock data must be provided as a pandas DataFrame.")
    if not isinstance(data.index, pd.DatetimeIndex):
        raise DataValidationError("The data index must be a pandas DatetimeIndex.")

    cleaned = data.copy()
    cleaned.index = pd.to_datetime(cleaned.index, errors="coerce")
    if cleaned.index.isna().any():
        raise DataValidationError("Stock data contains invalid trading dates.")

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in cleaned.columns]
    if missing_columns:
        raise DataValidationError(f"Missing required columns: {', '.join(missing_columns)}.")

    for column in cleaned.columns:
        if column in REQUIRED_COLUMNS or column == "Adj Close":
            cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

    if "Adj Close" in cleaned.columns:
        cleaned["Adj Close"] = cleaned["Close"].copy()

    cleaned = cleaned[~cleaned.index.duplicated(keep="first")]
    cleaned = cleaned.sort_index()
    cleaned = cleaned.dropna(subset=list(REQUIRED_COLUMNS))

    report = validate_stock_data(cleaned)
    if report.errors:
        raise DataValidationError("; ".join(report.errors))
    return cleaned
