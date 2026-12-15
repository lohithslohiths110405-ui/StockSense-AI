"""Standalone prediction worker behavior tests."""

from datetime import date, datetime
from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.models import Prediction, User
from app.workers.prediction_worker import (
    market_session_has_closed,
    run_prediction_outcome_worker,
)


class PredictionWorkerTests(TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)
        with self.session_factory() as session:
            self.user = User(
                full_name="Worker User",
                email="worker@example.com",
                hashed_password="hash",
            )
            session.add(self.user)
            session.commit()
            session.refresh(self.user)

    def tearDown(self) -> None:
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_market_close_timing_for_indian_and_us(self) -> None:
        target = date(2026, 11, 18)
        india_before = datetime(2026, 11, 18, 9, 59, tzinfo=ZoneInfo("UTC"))
        india_after = datetime(2026, 11, 18, 10, 1, tzinfo=ZoneInfo("UTC"))
        us_before = datetime(2026, 11, 18, 20, 59, tzinfo=ZoneInfo("UTC"))
        us_after = datetime(2026, 11, 18, 21, 1, tzinfo=ZoneInfo("UTC"))

        self.assertFalse(market_session_has_closed("INDIA", target, india_before))
        self.assertTrue(market_session_has_closed("INDIA", target, india_after))
        self.assertFalse(market_session_has_closed("US", target, us_before))
        self.assertTrue(market_session_has_closed("US", target, us_after))

    def test_pending_indian_and_us_records_complete_and_duplicate_run_is_safe(self) -> None:
        with self.session_factory() as session:
            session.add_all([
                Prediction(
                    user_id=self.user.id,
                    ticker="RELIANCE.NS",
                    market="INDIA",
                    predicted_closing_price=2500,
                    predicted_return=0.01,
                    prediction_date=date(2026, 11, 17),
                    target_date=date(2026, 11, 18),
                ),
                Prediction(
                    user_id=self.user.id,
                    ticker="AAPL",
                    market="US",
                    predicted_closing_price=260,
                    predicted_return=0.02,
                    prediction_date=date(2026, 11, 17),
                    target_date=date(2026, 11, 18),
                ),
            ])
            session.commit()

        closes = {
            "RELIANCE.NS": {date(2026, 11, 18): Decimal("2510.250000")},
            "AAPL": {date(2026, 11, 18): Decimal("261.500000")},
        }

        def close_fetcher(ticker: str, target_dates: set[date]) -> dict:
            target = next(iter(target_dates))
            return {target: closes[ticker][target]}

        now = datetime(2026, 11, 19, 12, 0, tzinfo=ZoneInfo("UTC"))
        with patch(
            "app.workers.prediction_worker.get_session_factory",
            return_value=self.session_factory,
        ):
            first = run_prediction_outcome_worker(now=now, close_fetcher=close_fetcher)
            second = run_prediction_outcome_worker(now=now, close_fetcher=close_fetcher)

        self.assertEqual(first["completed"], 2)
        self.assertEqual(second["completed"], 0)
        with self.session_factory() as session:
            records = session.query(Prediction).all()
            self.assertEqual(len(records), 2)
            self.assertTrue(all(record.status == "Completed" for record in records))
            self.assertTrue(all(record.actual_closing_price is not None for record in records))

    def test_worker_restart_preserves_completed_record_and_retries_pending_record(self) -> None:
        with self.session_factory() as session:
            session.add_all([
                Prediction(
                    user_id=self.user.id,
                    ticker="AAPL",
                    market="US",
                    predicted_closing_price=260,
                    predicted_return=0.02,
                    prediction_date=date(2026, 11, 17),
                    target_date=date(2026, 11, 18),
                    actual_closing_price=Decimal("261.500000"),
                ),
                Prediction(
                    user_id=self.user.id,
                    ticker="MSFT",
                    market="US",
                    predicted_closing_price=500,
                    predicted_return=0.01,
                    prediction_date=date(2026, 11, 17),
                    target_date=date(2026, 11, 18),
                ),
            ])
            session.commit()

        now = datetime(2026, 11, 19, 12, 0, tzinfo=ZoneInfo("UTC"))
        with patch(
            "app.workers.prediction_worker.get_session_factory",
            return_value=self.session_factory,
        ):
            result = run_prediction_outcome_worker(
                now=now,
                close_fetcher=lambda ticker, target_dates: {},
            )

        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["scanned"], 1)
        with self.session_factory() as session:
            records = session.query(Prediction).order_by(Prediction.id).all()
            self.assertEqual(records[0].actual_closing_price, Decimal("261.500000"))
            self.assertEqual(records[0].status, "Completed")
            self.assertIsNone(records[1].actual_closing_price)
            self.assertEqual(records[1].status, "Pending")

    def test_unavailable_data_keeps_record_pending(self) -> None:
        with self.session_factory() as session:
            session.add(
                Prediction(
                    user_id=self.user.id,
                    ticker="MSFT",
                    market="US",
                    predicted_closing_price=500,
                    predicted_return=0.01,
                    prediction_date=date(2026, 11, 17),
                    target_date=date(2026, 11, 18),
                )
            )
            session.commit()

        now = datetime(2026, 11, 19, 12, 0, tzinfo=ZoneInfo("UTC"))
        with patch(
            "app.workers.prediction_worker.get_session_factory",
            return_value=self.session_factory,
        ):
            result = run_prediction_outcome_worker(
                now=now,
                close_fetcher=lambda ticker, target_dates: {},
            )

        self.assertEqual(result["completed"], 0)
        with self.session_factory() as session:
            record = session.query(Prediction).one()
            self.assertIsNone(record.actual_closing_price)
            self.assertEqual(record.status, "Pending")
