"""Market-calendar and observed-close helpers for prediction outcomes."""

from datetime import date, timedelta
from decimal import Decimal
import math
from time import monotonic

import pandas as pd

from ml.data_collection.stock_data import (
    StockDataError,
    get_historical_data,
)

try:
    import exchange_calendars as xcals
    from exchange_calendars.errors import InvalidCalendarName
except ImportError:
    xcals = None
    InvalidCalendarName = KeyError


_ACTUAL_CLOSE_CACHE: dict[tuple[str, tuple[date, ...]], tuple[float, dict[date, Decimal]]] = {}
_ACTUAL_CLOSE_CACHE_TTL_SECONDS = 15 * 60


def get_next_valid_trading_date(
    reference_date: date,
    market: str,
    ticker: str | None = None,
) -> date | None:
    """Return the first valid exchange session after ``reference_date``."""

    if market not in {"INDIA", "US"}:
        return None

    start = pd.Timestamp(reference_date + timedelta(days=1))
    end = pd.Timestamp(reference_date + timedelta(days=31))

    if market == "INDIA" and ticker:
        try:
            history = get_historical_data(
                ticker,
                reference_date + timedelta(days=1),
                reference_date + timedelta(days=31),
            )
            for index in history.index:
                trading_date = pd.Timestamp(index).date()
                if trading_date > reference_date:
                    return trading_date
        except (StockDataError, KeyError, TypeError, ValueError):
            pass

    if xcals is not None:
        try:
            calendar_name = "XBOM" if market == "INDIA" else "XNYS"
            calendar = xcals.get_calendar(calendar_name)
            sessions = calendar.sessions_in_range(start, end)
            if len(sessions):
                return pd.Timestamp(sessions[0]).date()
        except (InvalidCalendarName, KeyError, ValueError, AttributeError, TypeError):
            pass

    sessions = pd.bdate_range(start=start, end=end)
    return pd.Timestamp(sessions[0]).date() if len(sessions) else None


def get_exact_actual_closes(
    ticker: str,
    target_dates: set[date],
) -> dict[date, Decimal]:
    """Fetch closes only for exact requested target dates."""

    if not target_dates:
        return {}

    cache_key = (ticker.upper(), tuple(sorted(target_dates)))
    now = monotonic()
    cached = _ACTUAL_CLOSE_CACHE.get(cache_key)
    if cached is not None:
        expires_at, cached_closes = cached
        if expires_at > now:
            return dict(cached_closes)

    start = min(target_dates)
    end = max(target_dates) + timedelta(days=1)
    try:
        history = get_historical_data(ticker, start, end)
    except (StockDataError, KeyError, TypeError, ValueError):
        _ACTUAL_CLOSE_CACHE[cache_key] = (
            now + _ACTUAL_CLOSE_CACHE_TTL_SECONDS,
            {},
        )
        return {}

    closes: dict[date, Decimal] = {}
    for index, row in history.iterrows():
        try:
            trading_date = pd.Timestamp(index).date()
        except (TypeError, ValueError):
            continue
        if trading_date not in target_dates:
            continue
        close = row.get("Close")
        if close is None:
            continue
        try:
            numeric_close = float(close)
        except (TypeError, ValueError):
            continue
        if math.isfinite(numeric_close) and numeric_close > 0:
            closes[trading_date] = Decimal(str(numeric_close)).quantize(Decimal("0.000001"))
    _ACTUAL_CLOSE_CACHE[cache_key] = (
        now + _ACTUAL_CLOSE_CACHE_TTL_SECONDS,
        closes,
    )
    return closes
