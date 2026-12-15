"""Authentication request and response schemas."""

from datetime import datetime
import re

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.phone import normalize_mobile_number


def validate_password_strength(value: str) -> str:
    if not re.search(r"[A-Z]", value):
        raise ValueError("Password must contain an uppercase letter.")
    if not re.search(r"[a-z]", value):
        raise ValueError("Password must contain a lowercase letter.")
    if not re.search(r"\d", value):
        raise ValueError("Password must contain a digit.")
    return value


class RegisterRequest(BaseModel):
    """New-user registration payload."""

    full_name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    mobile_number: str | None = Field(default=None, max_length=20)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Full name cannot be blank.")
        return normalized

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("mobile_number", mode="before")
    @classmethod
    def validate_mobile_number(cls, value: str | None) -> str | None:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        if not isinstance(value, str):
            raise ValueError("Enter a valid mobile number.")
        return normalize_mobile_number(value)


class LoginRequest(BaseModel):
    """User login payload accepting the new identifier or legacy email key."""

    identifier: str = Field(
        validation_alias=AliasChoices("identifier", "email"),
        min_length=1,
        max_length=320,
    )
    password: str = Field(min_length=1, max_length=128)

    @field_validator("identifier")
    @classmethod
    def normalize_identifier(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Email or mobile number is required.")
        return value


class ForgotPasswordRequest(BaseModel):
    """Password reset request payload."""

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Password reset completion payload."""

    token: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return validate_password_strength(value)


class MessageResponse(BaseModel):
    """Generic public authentication response."""

    message: str


class UserResponse(BaseModel):
    """Safe public user representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    created_at: datetime


class TokenResponse(BaseModel):
    """Bearer access-token response."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
