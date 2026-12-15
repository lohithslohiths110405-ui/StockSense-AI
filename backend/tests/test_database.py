"""SQLite tests for SQLAlchemy model definitions and operations."""

from datetime import date
import unittest

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.models import Prediction, User, Watchlist


class DatabaseModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine("sqlite:///:memory:")

        @event.listens_for(cls.engine, "connect")
        def enable_foreign_keys(dbapi_connection, connection_record) -> None:
            dbapi_connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(cls.engine)
        cls.session_factory = sessionmaker(bind=cls.engine)

    @classmethod
    def tearDownClass(cls) -> None:
        Base.metadata.drop_all(cls.engine)
        cls.engine.dispose()

    def test_tables_and_relationships_support_operations(self) -> None:
        with self.session_factory() as session:
            user = User(
                full_name="Test User",
                email="test@example.com",
                hashed_password="not-a-real-password",
            )
            user.watchlists.append(Watchlist(ticker="AAPL", market="US"))
            user.predictions.append(
                Prediction(
                    ticker="AAPL",
                    market="US",
                    predicted_closing_price=100,
                    predicted_return=0.01,
                    prediction_date=date(2026, 1, 2),
                )
            )
            session.add(user)
            session.commit()

            stored = session.scalar(select(User).where(User.email == "test@example.com"))
            self.assertIsNotNone(stored)
            self.assertEqual(len(stored.watchlists), 1)
            self.assertEqual(len(stored.predictions), 1)

    def test_email_is_unique(self) -> None:
        with self.session_factory() as session:
            session.add_all(
                [
                    User(full_name="One", email="same@example.com", hashed_password="x"),
                    User(full_name="Two", email="same@example.com", hashed_password="y"),
                ]
            )
            with self.assertRaises(Exception):
                session.commit()
            session.rollback()
