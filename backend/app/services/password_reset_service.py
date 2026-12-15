"""Password reset token lifecycle operations."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User


class PasswordResetServiceError(RuntimeError):
    """Base error for password reset operations."""


class InvalidPasswordResetTokenError(PasswordResetServiceError):
    """Raised when a password reset token is invalid, expired, or already used."""


def create_password_reset_token(db: Session, email: str) -> tuple[User, str] | None:
    """Create and persist a digest for an account's one-time reset token."""

    normalized_email = email.strip().lower()
    try:
        user = db.scalar(select(User).where(User.email == normalized_email))
        if user is None:
            return None

        db.execute(
            delete(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
        )
        token = secrets.token_urlsafe(32)
        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=_token_digest(token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(minutes=settings.password_reset_token_expire_minutes),
        )
        db.add(reset_record)
        db.commit()
        return user, token
    except SQLAlchemyError as error:
        db.rollback()
        raise PasswordResetServiceError("Unable to create a password reset request.") from error


def reset_user_password(db: Session, token: str, new_password: str) -> None:
    """Validate, consume, and atomically apply a password reset token."""

    try:
        reset_record = db.scalar(
            select(PasswordResetToken)
            .where(PasswordResetToken.token_hash == _token_digest(token))
            .with_for_update()
        )
        if reset_record is None:
            raise InvalidPasswordResetTokenError("Invalid or expired reset token.")

        expires_at = reset_record.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            db.delete(reset_record)
            db.commit()
            raise InvalidPasswordResetTokenError("Invalid or expired reset token.")

        user = db.get(User, reset_record.user_id)
        if user is None:
            db.delete(reset_record)
            db.commit()
            raise InvalidPasswordResetTokenError("Invalid or expired reset token.")

        user.hashed_password = hash_password(new_password)
        db.execute(
            delete(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
        )
        db.commit()
    except InvalidPasswordResetTokenError:
        raise
    except SQLAlchemyError as error:
        db.rollback()
        raise PasswordResetServiceError("Unable to reset the password.") from error


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
