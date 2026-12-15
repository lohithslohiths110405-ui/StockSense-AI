from datetime import date, timedelta
from unittest.mock import patch
import unittest

import pandas as pd

from app.services.stock_service import StockServiceError, get_stock_history


def _historical_frame() -> pd.DataFrame:
    index = pd.bdate_range("2026-01-02", periods=30)
    close = pd.Series(range(100, 130), index=index, dtype=float)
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


class StockHistoryServiceTests(unittest.TestCase):
    def test_supported_periods_request_their_backend_date_ranges(self) -> None:
        expected_days = {"1mo": 31, "3mo": 92, "6mo": 183, "1y": 366}
        end = date.today() + timedelta(days=1)

        for period, days in expected_days.items():
            with self.subTest(period=period), patch(
                "app.services.stock_service.get_historical_data",
                return_value=_historical_frame(),
            ) as get_data:
                result = get_stock_history("AAPL", "US", period)

            get_data.assert_called_once()
            self.assertEqual(get_data.call_args.args[1], end - timedelta(days=days))
            self.assertEqual(get_data.call_args.args[2], end)
            self.assertEqual(len(result["points"]), 30)

    def test_invalid_period_is_rejected(self) -> None:
        with self.assertRaises(StockServiceError):
            get_stock_history("AAPL", "US", "2y")

    def test_stock_history_uses_close_as_adj_close_alias(self) -> None:
        frame = _historical_frame()
        frame["Adj Close"] = frame["Close"] * 0.5
        with patch(
            "app.services.stock_service.get_historical_data",
            return_value=frame,
        ):
            result = get_stock_history("AAPL", "US", "1mo")
        for point in result["points"]:
            self.assertEqual(point["adj_close"], point["close"])


if __name__ == "__main__":
    unittest.main()
