"""Database engine and FastAPI session dependency."""

from collections.abc import Generator
from functools import lru_cache

from fastapi import HTTPException, status
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


class DatabaseConfigurationError(RuntimeError):
    """Raised when database configuration is missing or invalid."""


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create and cache the configured SQLAlchemy engine."""

    if not settings.database_url:
        raise DatabaseConfigurationError(
            "DATABASE_URL is not configured. Set it in backend/.env."
        )
    try:
        return create_engine(
            settings.database_url,
            pool_pre_ping=True,
        )
    except (SQLAlchemyError, ValueError) as error:
        raise DatabaseConfigurationError("Unable to configure the database engine.") from error


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return a cached session factory for the configured engine."""

    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped database session."""

    try:
        session = get_session_factory()()
    except (DatabaseConfigurationError, SQLAlchemyError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable.",
        ) from error
    try:
        yield session
    except SQLAlchemyError:
        session.rollback()
        raise
    finally:
        session.close()


def verify_database_connection() -> None:
    """Raise a clear error unless the configured database accepts a query."""

    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except (DatabaseConfigurationError, SQLAlchemyError) as error:
        raise DatabaseConfigurationError(
            "Database connection verification failed."
        ) from error
