"""Authenticated prediction-history operations."""

from datetime import date
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.prediction import Prediction
from app.models.user import User
from app.services.prediction_outcome_service import (
    get_exact_actual_closes,
    get_next_valid_trading_date,
)


class PredictionHistoryServiceError(RuntimeError):
    """Base prediction-history service error."""


def refresh_user_prediction_outcomes(db: Session, user: User) -> None:
    """Backfill missing target dates and exact observed closes once per history refresh."""

    try:
        records = list(
            db.scalars(
                select(Prediction).where(
                    Prediction.user_id == user.id,
                    (
                        Prediction.target_date.is_(None)
                        | Prediction.actual_closing_price.is_(None)
                    ),
                )
            )
        )
    except SQLAlchemyError:
        return

    changed = False
    target_dates_by_ticker: dict[str, set[date]] = defaultdict(set)

    for prediction in records:
        if prediction.target_date is None:
            prediction.target_date = get_next_valid_trading_date(
                prediction.prediction_date,
                prediction.market,
                prediction.ticker,
            )
            if prediction.target_date is not None:
                changed = True

        if (
            prediction.actual_closing_price is None
            and prediction.target_date is not None
            and prediction.target_date <= date.today()
        ):
            target_dates_by_ticker[prediction.ticker].add(prediction.target_date)

    for ticker, target_dates in target_dates_by_ticker.items():
        actual_closes = get_exact_actual_closes(ticker, target_dates)
        for prediction in records:
            if prediction.ticker != ticker or prediction.actual_closing_price is not None:
                continue
            if prediction.target_date in actual_closes:
                prediction.actual_closing_price = actual_closes[prediction.target_date]
                changed = True

    if changed:
        try:
            db.commit()
        except SQLAlchemyError:
            db.rollback()


def list_prediction_history(
    db: Session,
    user: User,
    *,
    limit: int,
    offset: int,
    ticker: str | None = None,
    market: str | None = None,
) -> list[Prediction]:
    """Return newest authenticated-user predictions with optional filters."""

    refresh_user_prediction_outcomes(db, user)
    query = select(Prediction).where(Prediction.user_id == user.id)
    if ticker:
        query = query.where(Prediction.ticker == ticker.upper())
    if market:
        query = query.where(Prediction.market == market)
    try:
        return list(
            db.scalars(
                query.order_by(Prediction.created_at.desc(), Prediction.id.desc())
                .limit(limit)
                .offset(offset)
            )
        )
    except SQLAlchemyError as error:
        raise PredictionHistoryServiceError("Unable to retrieve prediction history.") from error


def get_prediction_history_entry(
    db: Session,
    user: User,
    prediction_id: int,
) -> Prediction:
    """Return one prediction only when it belongs to the authenticated user."""

    refresh_user_prediction_outcomes(db, user)
    try:
        result = db.scalar(
            select(Prediction).where(
                Prediction.id == prediction_id,
                Prediction.user_id == user.id,
            )
        )
    except SQLAlchemyError as error:
        raise PredictionHistoryServiceError("Unable to retrieve the prediction.") from error
    if result is None:
        raise KeyError("Prediction not found.")
    return result


def save_forecast_prediction(
    db: Session,
    user: User,
    forecast: dict[str, object],
) -> Prediction:
    """Persist a successful forecast and its next exchange trading session."""

    reference_date = date.today()
    try:
        reference_date = date.fromisoformat(str(forecast["last_available_trading_date"]))
    except (KeyError, TypeError, ValueError):
        pass
    target_date = get_next_valid_trading_date(
        reference_date,
        str(forecast["market"]),
        str(forecast["ticker"]),
    )

    prediction = Prediction(
        user_id=user.id,
        ticker=str(forecast["ticker"]),
        market=str(forecast["market"]),
        predicted_closing_price=float(forecast["predicted_next_trading_day_closing_price"]),
        predicted_return=float(forecast["predicted_percentage_return"]) / 100,
        prediction_date=date.today(),
        target_date=target_date,
        actual_closing_price=None,
    )
    db.add(prediction)
    try:
        db.commit()
        db.refresh(prediction)
    except SQLAlchemyError as error:
        db.rollback()
        raise PredictionHistoryServiceError("Unable to save the forecast history.") from error
    return prediction
