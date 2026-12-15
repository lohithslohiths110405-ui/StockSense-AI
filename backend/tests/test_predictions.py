"""Mocked API tests for the forecast endpoint."""

from unittest.mock import patch
import unittest

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import get_current_user
from app.database.base import Base
from app.database.connection import get_db
from app.main import app
from app.models import Prediction, User, Watchlist  # noqa: F401


def _feature_frame(rows: int = 60) -> pd.DataFrame:
    index = pd.bdate_range("2024-01-02", periods=rows)
    close = pd.Series(range(100, 100 + rows), index=index, dtype=float)
    return pd.DataFrame(
        {
            "Open": close - 1,
            "High": close + 2,
            "Low": close - 2,
            "Close": close,
            "Adj Close": close,
            "Volume": 1000.0,
        },
        index=index,
    )


class MockModel:
    def predict(self, features: pd.DataFrame) -> list[float]:
        return [0.01] * len(features)


class PredictionEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(cls.engine)
        cls.session_factory = sessionmaker(bind=cls.engine)
        cls.user = User(
            full_name="Forecast User",
            email="forecast@example.com",
            hashed_password="hash",
        )
        with cls.session_factory() as session:
            session.add(cls.user)
            session.commit()
            session.refresh(cls.user)

        def override_db():
            with cls.session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[get_current_user] = lambda: cls.user
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(cls.engine)
        cls.engine.dispose()

    def test_forecast_endpoint_uses_mocked_data_and_model(self) -> None:
        feature_columns = [
            "Open", "High", "Low", "Close", "Adj Close", "Volume",
            "SMA_10", "EMA_10", "SMA_20", "EMA_20", "SMA_50", "EMA_50",
            "RSI_14", "MACD", "MACD_Signal", "Bollinger_Middle",
            "Bollinger_Upper", "Bollinger_Lower", "ATR_14", "Daily_Return",
            "Rolling_Volatility_10", "Rolling_Volatility_20", "Previous_Close",
            "Return_2D", "Return_3D", "Return_5D", "Return_10D",
            "High_Low_Range", "Open_Close_Pct_Change", "Volume_Pct_Change",
            "Volume_Lag_1D", "Volume_Lag_2D", "Volume_Lag_3D",
            "Volume_Lag_5D", "Volume_Lag_10D",
        ]
        with (
            patch("app.services.prediction_service.get_historical_data", return_value=_feature_frame()),
            patch("app.services.prediction_service._load_model", return_value=(MockModel(), feature_columns)),
        ):
            response = self.client.post(
                "/api/predictions/forecast",
                json={"ticker": "AAPL", "market": "US", "historical_period": "1y"},
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["latest_available_closing_price"], 159.0)
        self.assertEqual(body["predicted_next_trading_day_closing_price"], 160.59)
        self.assertEqual(body["predicted_percentage_return"], 1.0)
        with self.session_factory() as session:
            saved = session.query(Prediction).filter_by(user_id=self.user.id).one()
            self.assertIsNone(saved.actual_closing_price)
            self.assertIsNotNone(saved.target_date)

    def test_forecast_response_contains_real_series_and_holdout_metrics(self) -> None:
        feature_columns = [
            "Open", "High", "Low", "Close", "Adj Close", "Volume",
            "SMA_10", "EMA_10", "SMA_20", "EMA_20", "SMA_50", "EMA_50",
            "RSI_14", "MACD", "MACD_Signal", "Bollinger_Middle",
            "Bollinger_Upper", "Bollinger_Lower", "ATR_14", "Daily_Return",
            "Rolling_Volatility_10", "Rolling_Volatility_20", "Previous_Close",
            "Return_2D", "Return_3D", "Return_5D", "Return_10D",
            "High_Low_Range", "Open_Close_Pct_Change", "Volume_Pct_Change",
            "Volume_Lag_1D", "Volume_Lag_2D", "Volume_Lag_3D",
            "Volume_Lag_5D", "Volume_Lag_10D",
        ]
        with (
            patch("app.services.prediction_service.get_historical_data", return_value=_feature_frame(120)),
            patch("app.services.prediction_service._load_model", return_value=(MockModel(), feature_columns)),
        ):
            response = self.client.post(
                "/api/predictions/forecast",
                json={"ticker": "MSFT", "market": "US", "historical_period": "2y"},
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertGreater(len(body["historical_data"]), 0)
        self.assertEqual(body["forecast_data"][0]["is_forecast"], True)
        self.assertEqual(body["forecast_data"][0]["date"], "Next trading session")
        self.assertEqual(set(body["metrics"]), {
            "mae", "rmse", "r2", "unit", "evaluation_start",
            "evaluation_end", "sample_count", "mape_percent",
            "closing_price", "daily_return",
        })
        self.assertGreaterEqual(body["metrics"]["sample_count"], 5)
        self.assertTrue(body["evaluation_data"])
        self.assertLessEqual(
            body["metrics"]["evaluation_start"],
            body["metrics"]["evaluation_end"],
        )

    def test_forecast_endpoint_rejects_market_mismatch(self) -> None:
        response = self.client.post(
            "/api/predictions/forecast",
            json={"ticker": "AAPL", "market": "INDIA", "historical_period": "1y"},
        )
        self.assertEqual(response.status_code, 503)

    def test_forecast_endpoint_rejects_invalid_period(self) -> None:
        response = self.client.post(
            "/api/predictions/forecast",
            json={"ticker": "AAPL", "market": "US", "historical_period": "invalid"},
        )
        self.assertEqual(response.status_code, 422)
