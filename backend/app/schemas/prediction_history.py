"""Prediction-history API schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict


class PredictionHistoryResponse(BaseModel):
    """Persisted forecast and verification state."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticker: str
    market: Literal["INDIA", "US"]
    actual_closing_price: Decimal | None
    predicted_closing_price: Decimal
    predicted_return: Decimal
    prediction_date: date
    target_date: date | None
    created_at: datetime
    status: Literal["Pending", "Completed"]
    difference_amount: Decimal | None
    difference_percentage: Decimal | None
