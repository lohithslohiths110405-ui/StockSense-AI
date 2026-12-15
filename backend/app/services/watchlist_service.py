"""Authenticated watchlist operations."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.watchlist import Watchlist
from app.schemas.watchlist import WatchlistCreate


class WatchlistServiceError(RuntimeError):
    """Base watchlist service error."""


class DuplicateWatchlistError(WatchlistServiceError):
    """Raised when a user already watches the ticker in the market."""


class InvalidWatchlistTickerError(WatchlistServiceError):
    """Raised when ticker and market do not match."""


def add_watchlist_entry(db: Session, user: User, request: WatchlistCreate) -> Watchlist:
    """Add a unique ticker/market pair for the authenticated user."""

    if request.market == "INDIA" and not (
        request.ticker.endswith(".NS") or request.ticker.endswith(".BO")
    ):
        raise InvalidWatchlistTickerError("Indian tickers must end with .NS or .BO.")
    if request.market == "US" and "." in request.ticker:
        raise InvalidWatchlistTickerError("US tickers must use their unqualified symbol.")

    existing = db.scalar(
        select(Watchlist).where(
            Watchlist.user_id == user.id,
            Watchlist.ticker == request.ticker,
            Watchlist.market == request.market,
        )
    )
    if existing is not None:
        raise DuplicateWatchlistError("This ticker is already in your watchlist.")

    entry = Watchlist(user_id=user.id, ticker=request.ticker, market=request.market)
    db.add(entry)
    try:
        db.commit()
        db.refresh(entry)
    except IntegrityError as error:
        db.rollback()
        raise DuplicateWatchlistError("This ticker is already in your watchlist.") from error
    except SQLAlchemyError as error:
        db.rollback()
        raise WatchlistServiceError("Unable to save the watchlist entry.") from error
    return entry


def list_watchlist_entries(db: Session, user: User) -> list[Watchlist]:
    """Return only the authenticated user's entries."""

    return list(
        db.scalars(
            select(Watchlist)
            .where(Watchlist.user_id == user.id)
            .order_by(Watchlist.created_at.desc(), Watchlist.id.desc())
        )
    )


def delete_watchlist_entry(db: Session, user: User, watchlist_id: int) -> None:
    """Delete an entry only when it belongs to the authenticated user."""

    entry = db.scalar(
        select(Watchlist).where(
            Watchlist.id == watchlist_id,
            Watchlist.user_id == user.id,
        )
    )
    if entry is None:
        raise KeyError("Watchlist entry not found.")
    db.delete(entry)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise WatchlistServiceError("Unable to delete the watchlist entry.") from error
