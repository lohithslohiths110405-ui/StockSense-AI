"""API schema package."""

from app.schemas.prediction import ForecastRequest, ForecastResponse
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

__all__ = [
    "ForecastRequest",
    "ForecastResponse",
    "LoginRequest",
    "RegisterRequest",
    "TokenResponse",
    "UserResponse",
]
