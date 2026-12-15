"""Authentication business operations."""

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.core.phone import normalize_mobile_number
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthServiceError(RuntimeError):
    """Base error for authentication service failures."""


class DuplicateEmailError(AuthServiceError):
    """Raised when an email is already registered."""


class DuplicateMobileNumberError(AuthServiceError):
    """Raised when a mobile number is already registered."""


class DuplicateAccountIdentifierError(AuthServiceError):
    """Raised when an account email or mobile number is already registered."""


class InvalidCredentialsError(AuthServiceError):
    """Raised when login credentials are invalid."""


def register_user(db: Session, request: RegisterRequest) -> User:
    """Create a user with an Argon2 password hash."""

    email = str(request.email).lower()
    mobile_number = request.mobile_number
    existing = db.scalar(
        select(User).where(
            or_(
                User.email == email,
                User.mobile_number == mobile_number if mobile_number else False,
            )
        )
    )
    if existing is not None:
        if existing.email == email:
            raise DuplicateEmailError("An account with this email already exists.")
        raise DuplicateMobileNumberError("An account with this mobile number already exists.")

    user = User(
        full_name=request.full_name,
        email=email,
        mobile_number=mobile_number,
        hashed_password=hash_password(request.password),
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise DuplicateAccountIdentifierError(
            "An account with this email or mobile number already exists."
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise AuthServiceError("Unable to create the account.") from error
    return user


def authenticate_user(db: Session, request: LoginRequest) -> User:
    """Authenticate by email or normalized mobile number."""

    try:
        if "@" in request.identifier:
            user = db.scalar(
                select(User).where(User.email == request.identifier.lower())
            )
        else:
            try:
                mobile_number = normalize_mobile_number(request.identifier)
            except ValueError:
                mobile_number = None
            user = (
                db.scalar(select(User).where(User.mobile_number == mobile_number))
                if mobile_number
                else None
            )
    except SQLAlchemyError as error:
        raise AuthServiceError("Unable to authenticate the account.") from error
    if user is None or not verify_password(request.password, user.hashed_password):
        raise InvalidCredentialsError("Invalid email or mobile number or password.")
    return user


def create_login_token(user: User) -> str:
    """Create an access token for an authenticated user."""

    return create_access_token(str(user.id))
