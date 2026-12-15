"""Market-calendar and exact observed-price outcome tests."""

from datetime import date
from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

import pandas as pd

from app.services.prediction_outcome_service import (
    get_exact_actual_closes,
    get_next_valid_trading_date,
)


class PredictionOutcomeTests(TestCase):
    def test_next_valid_trading_date_skips_weekend(self) -> None:
        self.assertEqual(
            get_next_valid_trading_date(date(2026, 1, 2), "US"),
            date(2026, 1, 5),
        )

    def test_next_valid_trading_date_skips_indian_holiday(self) -> None:
        frame = pd.DataFrame(
            {"Close": [100.0, 101.0, 102.0]},
            index=pd.to_datetime(["2026-01-26", "2026-01-27", "2026-01-28"]),
        )
        with patch(
            "app.services.prediction_outcome_service.get_historical_data",
            return_value=frame,
        ):
            self.assertEqual(
                get_next_valid_trading_date(
                    date(2026, 1, 23),
                    "INDIA",
                    "RELIANCE.NS",
                ),
                date(2026, 1, 26),
            )

    def test_exact_actual_close_matches_only_requested_date(self) -> None:
        frame = pd.DataFrame(
            {"Close": [100.0, 101.25, 102.5]},
            index=pd.to_datetime(["2026-01-05", "2026-01-06", "2026-01-07"]),
        )
        with patch(
            "app.services.prediction_outcome_service.get_historical_data",
            return_value=frame,
        ):
            closes = get_exact_actual_closes(
                "AAPL",
                {date(2026, 1, 6)},
            )
        self.assertEqual(closes, {date(2026, 1, 6): Decimal("101.250000")})
