"""Verify database connectivity and create application tables when requested."""

import argparse

from app.database.base import Base
from app.database.connection import DatabaseConfigurationError, get_engine, verify_database_connection
from app.models import prediction, user, watchlist  # noqa: F401


def initialize_database(*, create_tables: bool = False) -> None:
    """Verify connectivity and optionally create tables for local development."""

    verify_database_connection()
    if create_tables:
        Base.metadata.create_all(bind=get_engine())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--create-tables",
        action="store_true",
        help="Create missing tables after verifying the connection.",
    )
    args = parser.parse_args()
    try:
        initialize_database(create_tables=args.create_tables)
    except DatabaseConfigurationError as error:
        raise SystemExit(str(error)) from error
    print("Database connection verified.")


if __name__ == "__main__":
    main()
