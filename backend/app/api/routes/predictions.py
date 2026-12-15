"""Prediction API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.prediction import ForecastRequest, ForecastResponse
from app.services.prediction_history_service import (
    PredictionHistoryServiceError,
    save_forecast_prediction,
)
from app.services.prediction_service import (
    ForecastDataError,
    ModelArtifactError,
    PredictionServiceError,
    forecast_next_trading_day,
)


router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post(
    "/forecast",
    response_model=ForecastResponse,
    status_code=status.HTTP_200_OK,
)
def forecast(
    request: ForecastRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ForecastResponse:
    """Generate a next-trading-day forecast from real historical data."""

    try:
        forecast_result = forecast_next_trading_day(
            request.ticker,
            request.market,
            request.historical_period,
        )
        save_forecast_prediction(db, user, forecast_result)
        return ForecastResponse(**forecast_result)
    except (ForecastDataError, ModelArtifactError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except PredictionServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    except PredictionHistoryServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
