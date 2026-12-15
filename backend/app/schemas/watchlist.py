"""Watchlist API schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WatchlistCreate(BaseModel):
    """Ticker to add to a user's watchlist."""

    ticker: str = Field(min_length=1, max_length=15)
    market: Literal["INDIA", "US"]

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized:
            raise ValueError("Ticker cannot be blank.")
        if any(character not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-" for character in normalized):
            raise ValueError("Ticker contains invalid characters.")
        return normalized


class WatchlistResponse(BaseModel):
    """Saved watchlist entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticker: str
    market: str
    created_at: datetime
