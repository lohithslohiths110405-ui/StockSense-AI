"""Historical stock-data service for frontend consumption."""

from datetime import date, timedelta
import math

import pandas as pd

from ml.data_collection.stock_data import (
    StockDataError,
    StockDataUnavailableError,
    get_historical_data,
)
from ml.feature_engineering.technical_indicators import add_technical_indicators


class StockServiceError(RuntimeError):
    """Raised when historical stock data cannot be prepared."""


def _period_start(period: str, end: date) -> date:
    if period == "1mo":
        days = 31
    elif period == "3mo":
        days = 92
    elif period == "6mo":
        days = 183
    elif period == "1y":
        days = 366
    else:
        raise StockServiceError("period must be one of 1mo, 3mo, 6mo, or 1y.")
    return end - timedelta(days=days)


def get_stock_history(ticker: str, market: str, period: str) -> dict[str, object]:
    """Retrieve actual OHLCV rows and causal technical indicators."""

    end = date.today() + timedelta(days=1)
    try:
        data = get_historical_data(ticker, _period_start(period, end), end)
        enriched = add_technical_indicators(data)
    except (StockDataError, ValueError, KeyError) as error:
        raise StockServiceError(str(error)) from error

    points: list[dict[str, object]] = []
    for index, row in enriched.iterrows():
        indicators: dict[str, float] = {}
        for column in ("RSI_14", "MACD", "SMA_20", "SMA_50", "EMA_20", "Bollinger_Upper", "Bollinger_Lower"):
            value = row.get(column)
            if pd.notna(value) and math.isfinite(float(value)):
                indicators[column] = float(value)
        points.append({
            "date": pd.Timestamp(index).date().isoformat(),
            "open": float(row["Open"]) if pd.notna(row.get("Open")) else None,
            "high": float(row["High"]) if pd.notna(row.get("High")) else None,
            "low": float(row["Low"]) if pd.notna(row.get("Low")) else None,
            "close": float(row["Close"]) if pd.notna(row.get("Close")) else None,
            "adj_close": float(row["Close"]) if pd.notna(row.get("Close")) else None,
            "volume": float(row["Volume"]) if pd.notna(row.get("Volume")) else None,
            "indicators": indicators,
        })
    exchange = "NSE" if market == "INDIA" and ticker.upper().endswith(".NS") else "NASDAQ" if market == "US" else "Market exchange"
    return {"ticker": ticker.upper(), "market": market, "exchange": exchange, "points": points}
