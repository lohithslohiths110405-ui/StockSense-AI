"""Historical stock-data retrieval through yfinance."""

from datetime import date, datetime
import re
from typing import TypeAlias

import pandas as pd
import yfinance as yf
from yfinance.exceptions import YFException

from ml.data_collection.market_config import EXAMPLE_TICKERS


DateInput: TypeAlias = str | date | datetime
DEFAULT_TICKERS = EXAMPLE_TICKERS
_TICKER_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9.-]{0,14}$")
_PRICE_COLUMNS = ("Open", "High", "Low", "Close", "Volume")


class StockDataError(Exception):
    """Base exception for stock-data collection failures."""


class InvalidTickerError(StockDataError, ValueError):
    """Raised when a ticker symbol is missing or malformed."""


class StockDataUnavailableError(StockDataError):
    """Raised when yfinance returns no usable data for a ticker."""


def _validate_ticker(ticker: str) -> str:
    if not isinstance(ticker, str):
        raise InvalidTickerError("Ticker must be a string.")

    normalized_ticker = ticker.strip().upper()
    if not normalized_ticker or not _TICKER_PATTERN.fullmatch(normalized_ticker):
        raise InvalidTickerError(f"Invalid ticker symbol: {ticker!r}.")
    return normalized_ticker


def _validate_date_range(start: DateInput, end: DateInput) -> tuple[DateInput, DateInput]:
    if start is None or end is None:
        raise ValueError("Both start and end dates are required.")

    try:
        start_date = pd.Timestamp(start)
        end_date = pd.Timestamp(end)
    except (TypeError, ValueError) as error:
        raise ValueError("Dates must be valid ISO date or datetime values.") from error

    if start_date >= end_date:
        raise ValueError("The start date must be earlier than the end date.")
    return start, end


def _normalize_columns(data: pd.DataFrame) -> pd.DataFrame:
    if isinstance(data.columns, pd.MultiIndex):
        data = data.copy()
        data.columns = data.columns.get_level_values(0)

    available_columns = [column for column in _PRICE_COLUMNS if column in data.columns]
    normalized = data.loc[:, available_columns].copy()
    if "Close" in normalized.columns:
        normalized["Adj Close"] = normalized["Close"].copy()
    return normalized


def get_historical_data(ticker: str, start: DateInput, end: DateInput) -> pd.DataFrame:
    """Return historical OHLCV data for a ticker and inclusive date range.

    The returned columns use unadjusted Yahoo Close for price fields. A legacy
    ``Adj Close`` compatibility column is set equal to ``Close``. A
    ``StockDataUnavailableError`` is raised when the
    provider returns no rows or no supported columns.
    """

    normalized_ticker = _validate_ticker(ticker)
    start, end = _validate_date_range(start, end)

    try:
        data = yf.download(
            normalized_ticker,
            start=start,
            end=end,
            auto_adjust=False,
            actions=False,
            progress=False,
            threads=False,
        )
    except (YFException, OSError, TypeError, ValueError) as error:
        raise StockDataError(
            f"Unable to download historical data for {normalized_ticker}."
        ) from error

    if data.empty:
        raise StockDataUnavailableError(
            f"No historical data was returned for {normalized_ticker}."
        )

    normalized_data = _normalize_columns(data)
    if normalized_data.empty:
        raise StockDataUnavailableError(
            f"No supported price columns were returned for {normalized_ticker}."
        )
    if "Close" not in normalized_data.columns:
        raise StockDataUnavailableError(
            f"No unadjusted Close column was returned for {normalized_ticker}."
        )
    normalized_data["Adj Close"] = normalized_data["Close"].copy()
    return normalized_data
