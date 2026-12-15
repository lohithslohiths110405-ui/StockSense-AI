"""Authenticated watchlist and prediction-history API tests."""

from datetime import date, datetime, timezone
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import get_current_user
from app.database.base import Base
from app.database.connection import get_db
from app.main import app
from app.models import Prediction, User, Watchlist
from app.services.prediction_history_service import refresh_user_prediction_outcomes


class WatchlistHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(cls.engine)
        cls.session_factory = sessionmaker(bind=cls.engine)
        cls.user = User(
            full_name="Owner", email="owner@example.com", hashed_password="hash"
        )
        cls.other_user = User(
            full_name="Other", email="other@example.com", hashed_password="hash"
        )
        with cls.session_factory() as session:
            session.add_all([cls.user, cls.other_user])
            session.commit()
            session.refresh(cls.user)
            session.refresh(cls.other_user)

        def override_db():
            with cls.session_factory() as session:
                yield session

        def override_user():
            return cls.user

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user] = override_user
        cls.client = TestClient(app)
        cls.secret_patch = patch.object(
            settings, "jwt_secret_key", "test-only-secret-with-at-least-32-bytes"
        )
        cls.secret_patch.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.secret_patch.stop()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(cls.engine)
        cls.engine.dispose()

    def test_watchlist_crud_and_duplicate_protection(self) -> None:
        created = self.client.post(
            "/api/watchlists/",
            json={"ticker": "AAPL", "market": "US"},
        )
        self.assertEqual(created.status_code, 201)
        duplicate = self.client.post(
            "/api/watchlists/",
            json={"ticker": "AAPL", "market": "US"},
        )
        self.assertEqual(duplicate.status_code, 409)
        listed = self.client.get("/api/watchlists/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        deleted = self.client.delete(f"/api/watchlists/{created.json()['id']}")
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get("/api/watchlists/").json(), [])

    def test_watchlist_ownership_is_enforced(self) -> None:
        with self.session_factory() as session:
            entry = Watchlist(
                user_id=self.other_user.id, ticker="MSFT", market="US"
            )
            session.add(entry)
            session.commit()
            entry_id = entry.id
        response = self.client.delete(f"/api/watchlists/{entry_id}")
        self.assertEqual(response.status_code, 404)

    def test_prediction_history_filters_paginates_and_enforces_ownership(self) -> None:
        with self.session_factory() as session:
            records = [
                Prediction(
                    user_id=self.user.id,
                    ticker="AAPL",
                    market="US",
                    predicted_closing_price=101,
                    predicted_return=0.01,
                    prediction_date=date(2026, 1, 2),
                    created_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
                ),
                Prediction(
                    user_id=self.user.id,
                    ticker="MSFT",
                    market="US",
                    predicted_closing_price=202,
                    predicted_return=0.02,
                    prediction_date=date(2026, 1, 3),
                    created_at=datetime(2026, 1, 3, tzinfo=timezone.utc),
                ),
                Prediction(
                    user_id=self.other_user.id,
                    ticker="TSLA",
                    market="US",
                    predicted_closing_price=303,
                    predicted_return=0.03,
                    prediction_date=date(2026, 1, 4),
                ),
            ]
            session.add_all(records)
            session.commit()
            owner_id = records[1].id
            other_id = records[2].id

        response = self.client.get("/api/predictions/history/?limit=1&offset=0&ticker=MSFT")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["ticker"], "MSFT")
        self.assertEqual(
            self.client.get(f"/api/predictions/history/{owner_id}").status_code, 200
        )
        self.assertEqual(
            self.client.get(f"/api/predictions/history/{other_id}").status_code, 404
        )

    def test_history_backfills_target_and_exact_actual_close(self) -> None:
        with patch(
            "app.services.prediction_history_service.get_exact_actual_closes",
            return_value={},
        ):
            with self.session_factory() as session:
                record = Prediction(
                    user_id=self.user.id,
                    ticker="AAPL",
                    market="US",
                    predicted_closing_price=100,
                    predicted_return=0.01,
                    prediction_date=date(2026, 1, 2),
                    target_date=None,
                    actual_closing_price=None,
                )
                session.add(record)
                session.commit()
                session.refresh(record)
                record_id = record.id
                refresh_user_prediction_outcomes(session, self.user)

        with patch(
            "app.services.prediction_history_service.get_exact_actual_closes",
            return_value={date(2026, 1, 5): 101},
        ):
            with self.session_factory() as session:
                record = session.get(Prediction, record_id)
                record.target_date = date(2026, 1, 5)
                record.actual_closing_price = None
                session.commit()
                refresh_user_prediction_outcomes(session, self.user)
                session.refresh(record)
                self.assertEqual(record.actual_closing_price, 101)

    def test_history_leaves_missing_actual_data_pending(self) -> None:
        with self.session_factory() as session:
            record = Prediction(
                user_id=self.user.id,
                ticker="NOQUOTEDATA",
                market="US",
                predicted_closing_price=100,
                predicted_return=0.01,
                prediction_date=date(2026, 1, 2),
                target_date=date(2026, 1, 5),
                actual_closing_price=None,
            )
            session.add(record)
            session.commit()
            record_id = record.id

        with patch(
            "app.services.prediction_history_service.get_exact_actual_closes",
            return_value={},
        ):
            response = self.client.get(f"/api/predictions/history/{record_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Pending")

    def test_prediction_history_difference_fields_for_completed_record(self) -> None:
        with self.session_factory() as session:
            record = Prediction(
                user_id=self.user.id,
                ticker="RELIANCE.NS",
                market="INDIA",
                predicted_closing_price=2505.25,
                predicted_return=0.01,
                prediction_date=date(2026, 11, 17),
                target_date=date(2026, 11, 18),
                actual_closing_price=2500,
            )
            session.add(record)
            session.commit()
            record_id = record.id

        response = self.client.get(f"/api/predictions/history/{record_id}")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "Completed")
        self.assertAlmostEqual(float(body["difference_amount"]), 5.25)
        self.assertAlmostEqual(float(body["difference_percentage"]), 0.21, places=2)

    def test_pending_record_difference_fields_are_null(self) -> None:
        with self.session_factory() as session:
            record = Prediction(
                user_id=self.user.id,
                ticker="AAPL",
                market="US",
                predicted_closing_price=101,
                predicted_return=0.01,
                prediction_date=date(2026, 11, 17),
                target_date=date(2099, 11, 18),
                actual_closing_price=None,
            )
            session.add(record)
            session.commit()
            record_id = record.id

        response = self.client.get(f"/api/predictions/history/{record_id}")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "Pending")
        self.assertIsNone(body["difference_amount"])
        self.assertIsNone(body["difference_percentage"])

    def test_zero_actual_close_returns_no_percentage(self) -> None:
        record = Prediction(
            user_id=self.user.id,
            ticker="AAPL",
            market="US",
            predicted_closing_price=101,
            predicted_return=0.01,
            prediction_date=date(2026, 11, 17),
            target_date=date(2026, 11, 18),
            actual_closing_price=0,
        )
        self.assertIsNotNone(record.difference_amount)
        self.assertIsNone(record.difference_percentage)


if __name__ == "__main__":
    unittest.main()
