"""Independent worker for completing stock prediction outcomes."""

from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
import logging
from threading import Lock
from typing import Callable
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_session_factory
from app.models.prediction import Prediction
from app.services.prediction_outcome_service import (
    get_exact_actual_closes,
    get_next_valid_trading_date,
)


LOGGER = logging.getLogger("stocksense.prediction_worker")
MARKET_TIMEZONES = {
    "INDIA": ZoneInfo("Asia/Kolkata"),
    "US": ZoneInfo("America/New_York"),
}
MARKET_CLOSE_HOURS = {
    "INDIA": (15, 30),
    "US": (16, 0),
}
_WORKER_LOCK = Lock()

CloseFetcher = Callable[[str, set], dict]


def market_session_has_closed(market: str, target_date, now: datetime) -> bool:
    """Return whether the target session should have produced a close."""

    timezone = MARKET_TIMEZONES.get(market)
    if timezone is None:
        return False

    local_now = now.astimezone(timezone) if now.tzinfo is not None else now.replace(tzinfo=timezone)
    if target_date < local_now.date():
        return True
    if target_date > local_now.date():
        return False

    close_hour, close_minute = MARKET_CLOSE_HOURS[market]
    return (
        local_now.hour,
        local_now.minute,
    ) >= (close_hour, close_minute)


def run_prediction_outcome_worker(
    *,
    now: datetime | None = None,
    close_fetcher: CloseFetcher = get_exact_actual_closes,
) -> dict[str, int]:
    """Process pending predictions safely and return execution counts."""

    if not _WORKER_LOCK.acquire(blocking=False):
        LOGGER.info("Another prediction outcome execution is already running.")
        return {"scanned": 0, "completed": 0, "skipped": 0, "overlap": 1}

    counts = {"scanned": 0, "completed": 0, "skipped": 0, "overlap": 0}
    current_time = now or datetime.now(tz=ZoneInfo("UTC"))

    try:
        session_factory = get_session_factory()
        with session_factory() as db:
            try:
                records = list(
                    db.scalars(
                        select(Prediction).where(
                            Prediction.actual_closing_price.is_(None)
                        )
                    )
                )
            except Exception:
                LOGGER.exception("Unable to query pending prediction records.")
                db.rollback()
                return counts

            counts["scanned"] = len(records)
            eligible_by_ticker: dict[str, set] = defaultdict(set)
            record_ids_by_ticker: dict[str, list[int]] = defaultdict(list)

            for prediction in records:
                if prediction.target_date is None:
                    prediction.target_date = get_next_valid_trading_date(
                        prediction.prediction_date,
                        prediction.market,
                        prediction.ticker,
                    )

                if (
                    prediction.target_date is not None
                    and market_session_has_closed(
                        prediction.market,
                        prediction.target_date,
                        current_time,
                    )
                ):
                    eligible_by_ticker[prediction.ticker].add(prediction.target_date)
                    record_ids_by_ticker[prediction.ticker].append(prediction.id)
                else:
                    counts["skipped"] += 1

            if eligible_by_ticker:
                try:
                    db.commit()
                except Exception:
                    LOGGER.exception("Unable to persist backfilled target dates.")
                    db.rollback()

            for ticker, target_dates in eligible_by_ticker.items():
                try:
                    closes = close_fetcher(ticker, target_dates)
                except Exception:
                    LOGGER.exception("Unable to retrieve closes for %s.", ticker)
                    closes = {}

                if not closes:
                    counts["skipped"] += len(record_ids_by_ticker[ticker])
                    LOGGER.info("No exact close available for %s.", ticker)
                    continue

                try:
                    eligible_records = list(
                        db.scalars(
                            select(Prediction).where(
                                Prediction.id.in_(record_ids_by_ticker[ticker]),
                                Prediction.actual_closing_price.is_(None),
                            )
                        )
                    )
                    for prediction in eligible_records:
                        close = closes.get(prediction.target_date)
                        if close is None:
                            counts["skipped"] += 1
                            continue
                        try:
                            numeric_close = Decimal(str(close))
                        except (ArithmeticError, TypeError, ValueError):
                            counts["skipped"] += 1
                            continue
                        if not numeric_close.is_finite() or numeric_close <= 0:
                            counts["skipped"] += 1
                            continue
                        prediction.actual_closing_price = numeric_close
                        counts["completed"] += 1
                    db.commit()
                except Exception:
                    LOGGER.exception("Unable to save actual closes for %s.", ticker)
                    db.rollback()
                    counts["skipped"] += len(record_ids_by_ticker[ticker])
    except Exception:
        LOGGER.exception("Prediction outcome worker execution failed.")
    finally:
        _WORKER_LOCK.release()

    LOGGER.info(
        "Prediction worker finished: scanned=%d completed=%d skipped=%d",
        counts["scanned"],
        counts["completed"],
        counts["skipped"],
    )
    return counts
