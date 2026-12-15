"""Validation rules for historical OHLCV data."""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = ("Open", "High", "Low", "Close", "Volume")
OPTIONAL_COLUMNS = ()


class DataValidationError(ValueError):
    """Raised when stock data violates a required validation rule."""


@dataclass
class ValidationReport:
    """Structured results from validating a stock-data frame."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_values: dict[str, int] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def validate_stock_data(data: pd.DataFrame, *, raise_on_error: bool = False) -> ValidationReport:
    """Validate columns, index ordering, values, and OHLC relationships."""

    report = ValidationReport()
    if not isinstance(data, pd.DataFrame):
        report.errors.append("Stock data must be provided as a pandas DataFrame.")
        return _finish(report, raise_on_error)

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing_columns:
        report.errors.append(f"Missing required columns: {', '.join(missing_columns)}.")
        return _finish(report, raise_on_error)

    if not isinstance(data.index, pd.DatetimeIndex):
        report.errors.append("The data index must be a pandas DatetimeIndex.")
    elif data.index.has_duplicates:
        report.errors.append("Duplicate trading dates were found.")
    elif not data.index.is_monotonic_increasing:
        report.errors.append("Trading dates must be sorted in ascending order.")

    for column in (*REQUIRED_COLUMNS, *OPTIONAL_COLUMNS):
        if column in data.columns:
            missing_count = int(data[column].isna().sum())
            if missing_count:
                report.missing_values[column] = missing_count
                report.warnings.append(f"{column} contains {missing_count} missing value(s).")
            if not pd.api.types.is_numeric_dtype(data[column]):
                report.errors.append(f"{column} must have a numeric data type.")

    numeric_columns = [column for column in REQUIRED_COLUMNS if column in data.columns]
    numeric_data = data[numeric_columns].apply(pd.to_numeric, errors="coerce")
    if np.isinf(numeric_data.to_numpy(dtype=float, na_value=np.nan)).any():
        report.errors.append("OHLCV data contains infinite values.")

    price_columns = ("Open", "High", "Low", "Close")
    valid_prices = data[list(price_columns)].notna().all(axis=1)
    if valid_prices.any():
        prices = data.loc[valid_prices, list(price_columns)]
        if (prices <= 0).any().any():
            report.errors.append("OHLC prices must be positive.")
        if (prices["Low"] > prices[["Open", "Close", "High"]].min(axis=1)).any():
            report.errors.append("Low must not exceed Open, Close, or High.")
        if (prices["High"] < prices[["Open", "Close", "Low"]].max(axis=1)).any():
            report.errors.append("High must not be below Open, Close, or Low.")

    valid_volume = data["Volume"].dropna()
    if (valid_volume < 0).any():
        report.errors.append("Volume must not be negative.")

    return _finish(report, raise_on_error)


def _finish(report: ValidationReport, raise_on_error: bool) -> ValidationReport:
    if raise_on_error and report.errors:
        raise DataValidationError("; ".join(report.errors))
    return report
