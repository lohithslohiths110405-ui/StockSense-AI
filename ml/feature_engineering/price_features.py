"""Historical price and volume features for supervised learning."""

import pandas as pd
import math


def convert_return_to_price(previous_close: float, predicted_return: float) -> float:
    """Convert a next-session return to a close using the unadjusted Close."""

    previous = float(previous_close)
    predicted = float(predicted_return)
    if not math.isfinite(previous) or previous <= 0:
        raise ValueError("Previous closing price must be a finite positive value.")
    if not math.isfinite(predicted):
        raise ValueError("Predicted return must be finite.")
    converted = previous * (1 + predicted)
    if not math.isfinite(converted) or converted <= 0:
        raise ValueError("Converted closing price must be finite and positive.")
    return converted


def add_price_features(data: pd.DataFrame) -> pd.DataFrame:
    """Add lagged features and next-trading-session targets.

    ``shift(-1)`` follows the next available row in the sorted trading-session
    index, so weekends and market holidays are not treated as price sessions.
    """

    result = data.copy()
    close = result["Close"]
    volume = result["Volume"]

    result["Previous_Close"] = close.shift(1)
    for period in (2, 3, 5, 10):
        result[f"Return_{period}D"] = close.pct_change(periods=period)
    result["High_Low_Range"] = result["High"] - result["Low"]
    result["Open_Close_Pct_Change"] = (result["Close"] / result["Open"]) - 1
    result["Volume_Pct_Change"] = volume.pct_change()
    for lag in (1, 2, 3, 5, 10):
        result[f"Volume_Lag_{lag}D"] = volume.shift(lag)

    next_close = close.shift(-1)
    result["Target_Next_Day_Return"] = (next_close / close) - 1
    result["Target_Next_Day_Close"] = next_close
    return result
