"""Authenticated watchlist routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.watchlist import WatchlistCreate, WatchlistResponse
from app.services.watchlist_service import (
    DuplicateWatchlistError,
    InvalidWatchlistTickerError,
    WatchlistServiceError,
    add_watchlist_entry,
    delete_watchlist_entry,
    list_watchlist_entries,
)


router = APIRouter(prefix="/watchlists", tags=["watchlists"])


@router.post("/", response_model=WatchlistResponse, status_code=status.HTTP_201_CREATED)
def add_watchlist(
    request: WatchlistCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> WatchlistResponse:
    try:
        return add_watchlist_entry(db, user, request)
    except InvalidWatchlistTickerError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    except DuplicateWatchlistError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except WatchlistServiceError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error


@router.get("/", response_model=list[WatchlistResponse])
def get_watchlists(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[WatchlistResponse]:
    try:
        return list_watchlist_entries(db, user)
    except WatchlistServiceError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error


@router.delete("/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_watchlist(
    watchlist_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    try:
        delete_watchlist_entry(db, user, watchlist_id)
    except KeyError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except WatchlistServiceError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error
