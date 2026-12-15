"""Authenticated prediction-history routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.prediction_history import PredictionHistoryResponse
from app.services.prediction_history_service import (
    PredictionHistoryServiceError,
    get_prediction_history_entry,
    list_prediction_history,
)


router = APIRouter(prefix="/predictions/history", tags=["prediction history"])


@router.get("", response_model=list[PredictionHistoryResponse])
def get_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ticker: str | None = Query(default=None, min_length=1, max_length=15),
    market: str | None = Query(default=None, pattern="^(INDIA|US)$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[PredictionHistoryResponse]:
    try:
        return list_prediction_history(
            db, user, limit=limit, offset=offset,
            ticker=ticker.upper() if ticker else None,
            market=market,
        )
    except PredictionHistoryServiceError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error


@router.get("/{prediction_id}", response_model=PredictionHistoryResponse)
def get_history_entry(
    prediction_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PredictionHistoryResponse:
    try:
        return get_prediction_history_entry(db, user, prediction_id)
    except KeyError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except PredictionHistoryServiceError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error
