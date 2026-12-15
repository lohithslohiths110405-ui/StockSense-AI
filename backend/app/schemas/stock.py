"""Historical stock-data API schemas."""

from pydantic import BaseModel, Field


class HistoricalStockPoint(BaseModel):
    date: str
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    adj_close: float | None = None
    volume: float | None = None
    indicators: dict[str, float] = Field(default_factory=dict)


class HistoricalStockResponse(BaseModel):
    ticker: str
    market: str
    exchange: str
    points: list[HistoricalStockPoint]
