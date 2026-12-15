"""Prediction API request and response schemas."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ForecastHistoricalPoint(BaseModel):
    """Observed closing price from the forecast input history."""

    date: str
    actual: float


class ForecastEvaluationPoint(BaseModel):
    """Chronological holdout observation and saved-model prediction."""

    date: str
    actual: float
    predicted: float


class ForecastPoint(BaseModel):
    """Predicted close for the next available trading session."""

    date: str
    predicted: float
    is_forecast: bool = True


class ForecastMetrics(BaseModel):
    """Closing-price metrics from a chronological holdout period."""

    mae: float
    rmse: float
    r2: float | None
    mape_percent: float | None = None
    unit: str
    evaluation_start: str
    evaluation_end: str
    sample_count: int
    closing_price: dict[str, object] | None = None
    daily_return: dict[str, object] | None = None


class ForecastRequest(BaseModel):
    """Request for a next-trading-day closing-price forecast."""

    ticker: str = Field(min_length=1, max_length=15)
    market: Literal["INDIA", "US"]
    historical_period: str = Field(default="2y", pattern=r"^\d+(d|mo|y)$")

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        return value.strip().upper()


class ForecastResponse(BaseModel):
    """Forecast response returned by the prediction endpoint."""

    ticker: str
    market: Literal["INDIA", "US"]
    latest_available_closing_price: float
    predicted_next_trading_day_closing_price: float
    predicted_percentage_return: float
    last_available_trading_date: str
    forecast_target_description: str
    model_name: str
    historical_data: list[ForecastHistoricalPoint] = Field(default_factory=list)
    forecast_data: list[ForecastPoint] = Field(default_factory=list)
    evaluation_data: list[ForecastEvaluationPoint] = Field(default_factory=list)
    metrics: ForecastMetrics | None = None
