"""Authentication API routes."""

import logging
from urllib.parse import urlencode

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    AuthServiceError,
    DuplicateAccountIdentifierError,
    DuplicateEmailError,
    DuplicateMobileNumberError,
    InvalidCredentialsError,
    authenticate_user,
    create_login_token,
    register_user,
)
from app.services.email_service import EmailDeliveryError, send_password_reset_email
from app.services.password_reset_service import (
    InvalidPasswordResetTokenError,
    PasswordResetServiceError,
    create_password_reset_token,
    reset_user_password,
)


router = APIRouter(prefix="/auth", tags=["authentication"])
logger = logging.getLogger(__name__)
PASSWORD_RESET_REQUEST_MESSAGE = (
    "If an account exists for that email, password reset instructions will be sent."
)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: Session = Depends(get_db)) -> User:
    """Register a new user."""

    try:
        return register_user(db, request)
    except DuplicateEmailError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except (DuplicateMobileNumberError, DuplicateAccountIdentifierError) as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except AuthServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate a user and return a bearer token."""

    try:
        user = authenticate_user(db, request)
        return TokenResponse(access_token=create_login_token(user), user=user)
    except InvalidCredentialsError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    except AuthServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is not configured.",
        ) from error


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def forgot_password(
    request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Request a password reset without revealing whether the email is registered."""

    try:
        reset_request = create_password_reset_token(db, str(request.email))
    except PasswordResetServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to process the password reset request.",
        ) from error

    if reset_request is not None:
        user, token = reset_request
        reset_url = (
            f"{settings.frontend_url.rstrip('/')}/reset-password?"
            f"{urlencode({'token': token})}"
        )
        background_tasks.add_task(_deliver_password_reset, user.email, reset_url)

    return MessageResponse(message=PASSWORD_RESET_REQUEST_MESSAGE)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Consume a one-time reset token and set a new password."""

    try:
        reset_user_password(db, request.token, request.new_password)
    except InvalidPasswordResetTokenError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token.",
        ) from error
    except PasswordResetServiceError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to reset the password.",
        ) from error
    return MessageResponse(message="Password reset successful. You can now sign in.")


@router.get("/me", response_model=UserResponse)
def current_user(user: User = Depends(get_current_user)) -> User:
    """Return the authenticated user's safe profile."""

    return user


def _deliver_password_reset(to_email: str, reset_url: str) -> None:
    try:
        send_password_reset_email(to_email, reset_url)
    except EmailDeliveryError:
        logger.exception("Password reset email delivery failed.")
