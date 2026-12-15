"""Technical indicators calculated using current and historical observations."""

import numpy as np
import pandas as pd


def add_technical_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Add trailing technical indicators without using future observations."""

    result = data.copy()
    close = result["Close"]
    high = result["High"]
    low = result["Low"]

    for window in (10, 20, 50):
        result[f"SMA_{window}"] = close.rolling(window=window, min_periods=window).mean()
        result[f"EMA_{window}"] = close.ewm(
            span=window, min_periods=window, adjust=False
        ).mean()

    price_change = close.diff()
    gains = price_change.clip(lower=0)
    losses = -price_change.clip(upper=0)
    average_gain = gains.rolling(window=14, min_periods=14).mean()
    average_loss = losses.rolling(window=14, min_periods=14).mean()
    relative_strength = average_gain / average_loss.replace(0, np.nan)
    result["RSI_14"] = 100 - (100 / (1 + relative_strength))
    result.loc[(average_loss == 0) & (average_gain > 0), "RSI_14"] = 100.0
    result.loc[(average_loss == 0) & (average_gain == 0), "RSI_14"] = 50.0

    ema_12 = close.ewm(span=12, min_periods=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, min_periods=26, adjust=False).mean()
    result["MACD"] = ema_12 - ema_26
    result["MACD_Signal"] = result["MACD"].ewm(
        span=9, min_periods=9, adjust=False
    ).mean()

    rolling_mean = close.rolling(window=20, min_periods=20).mean()
    rolling_std = close.rolling(window=20, min_periods=20).std()
    result["Bollinger_Middle"] = rolling_mean
    result["Bollinger_Upper"] = rolling_mean + 2 * rolling_std
    result["Bollinger_Lower"] = rolling_mean - 2 * rolling_std

    previous_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    result["ATR_14"] = true_range.rolling(window=14, min_periods=14).mean()

    result["Daily_Return"] = close.pct_change()
    result["Rolling_Volatility_10"] = result["Daily_Return"].rolling(
        window=10, min_periods=10
    ).std()
    result["Rolling_Volatility_20"] = result["Daily_Return"].rolling(
        window=20, min_periods=20
    ).std()
    return result
