"""Cached XGBoost forecasting service for the FastAPI layer."""

from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys
from threading import Lock
from typing import Any

import numpy as np
import pandas as pd
from xgboost import XGBRegressor


PROJECT_ROOT = Path(__file__).resolve().parents[3]
ML_ARTIFACT_DIRECTORY = PROJECT_ROOT / "ml" / "artifacts" / "xgboost"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.data_collection.stock_data import StockDataError, get_historical_data
from ml.feature_engineering.feature_pipeline import build_feature_dataset
from ml.feature_engineering.price_features import convert_return_to_price
from ml.preprocessing.data_validation import DataValidationError
from ml.preprocessing.data_cleaning import clean_stock_data
from ml.training.metrics import evaluate_predictions


class PredictionServiceError(RuntimeError):
    """Base class for expected prediction-service failures."""


class ModelArtifactError(PredictionServiceError):
    """Raised when the model or its feature configuration is unavailable."""


class ForecastDataError(PredictionServiceError):
    """Raised when historical data cannot support a forecast."""


_MODEL_LOCK = Lock()
_MODEL: XGBRegressor | None = None
_FEATURE_COLUMNS: list[str] | None = None
_PERIOD_PATTERN = re.compile(r"^(?P<amount>\d+)(?P<unit>d|mo|y)$")
_MODEL_NAME = "XGBoost next-trading-day return model"


def _load_model() -> tuple[XGBRegressor, list[str]]:
    global _MODEL, _FEATURE_COLUMNS
    if _MODEL is not None and _FEATURE_COLUMNS is not None:
        return _MODEL, _FEATURE_COLUMNS

    with _MODEL_LOCK:
        if _MODEL is not None and _FEATURE_COLUMNS is not None:
            return _MODEL, _FEATURE_COLUMNS
        model_path = ML_ARTIFACT_DIRECTORY / "xgboost_return_model.json"
        columns_path = ML_ARTIFACT_DIRECTORY / "feature_columns.json"
        if not model_path.is_file() or not columns_path.is_file():
            raise ModelArtifactError(
                f"Required model artifacts are missing from {ML_ARTIFACT_DIRECTORY}."
            )
        try:
            feature_columns = json.loads(columns_path.read_text(encoding="utf-8"))
            if not isinstance(feature_columns, list) or not all(
                isinstance(column, str) for column in feature_columns
            ):
                raise ValueError("Feature column configuration must be a list of strings.")
            model = XGBRegressor()
            model.load_model(model_path)
        except (OSError, ValueError, TypeError) as error:
            raise ModelArtifactError("Unable to load the trained model artifacts.") from error
        _MODEL = model
        _FEATURE_COLUMNS = feature_columns
        return model, feature_columns


def _period_start(period: str, end: date) -> date:
    match = _PERIOD_PATTERN.fullmatch(period)
    if not match:
        raise ForecastDataError("historical_period must use a value such as 6mo, 1y, or 2y.")
    amount = int(match.group("amount"))
    unit = match.group("unit")
    if amount < 1:
        raise ForecastDataError("historical_period must be positive.")
    if unit == "d":
        return end - timedelta(days=amount)
    if unit == "mo":
        return (pd.Timestamp(end) - pd.DateOffset(months=amount)).date()
    return (pd.Timestamp(end) - pd.DateOffset(years=amount)).date()


def _validate_market_ticker(ticker: str, market: str) -> None:
    if market == "INDIA":
        if not (ticker.endswith(".NS") or ticker.endswith(".BO")):
            raise ForecastDataError("Indian tickers must end with .NS or .BO.")
    elif market == "US":
        if "." in ticker:
            raise ForecastDataError("US tickers must use their unqualified symbol, such as AAPL.")
    else:
        raise ForecastDataError("market must be INDIA or US.")


def _evaluate_saved_model(
    model: XGBRegressor,
    features: pd.DataFrame,
    feature_columns: list[str],
) -> tuple[dict[str, object] | None, list[dict[str, object]]]:
    """Evaluate the saved model on the chronological final 20% of observations."""

    complete = features.dropna(
        subset=feature_columns + [
            "Target_Next_Day_Close",
            "Target_Next_Day_Return",
        ]
    )
    if len(complete) < 20:
        return None, []

    test_size = max(5, int(len(complete) * 0.2))
    if test_size >= len(complete):
        return None, []
    test = complete.iloc[-test_size:]

    try:
        predicted_returns = np.asarray(model.predict(test[feature_columns]), dtype=float)
    except (ValueError, TypeError, IndexError) as error:
        raise PredictionServiceError(
            "The trained model could not evaluate the chronological holdout."
        ) from error
    if predicted_returns.shape != (len(test),) or not np.isfinite(predicted_returns).all():
        raise PredictionServiceError(
            "The trained model returned invalid evaluation predictions."
        )

    try:
        predicted_prices = np.asarray([
            convert_return_to_price(close, predicted_return)
            for close, predicted_return in zip(
                test["Close"].to_numpy(dtype=float),
                predicted_returns,
                strict=True,
            )
        ], dtype=float)
    except ValueError as error:
        raise PredictionServiceError("Unable to convert a model return to a closing price.") from error
    actual_prices = test["Target_Next_Day_Close"].to_numpy(dtype=float)
    if not np.isfinite(predicted_prices).all() or not np.isfinite(actual_prices).all():
        raise PredictionServiceError("Evaluation prices must be finite.")

    evaluation_data = [
        {
            "date": index.date().isoformat(),
            "actual": float(actual),
            "predicted": float(predicted),
        }
        for index, actual, predicted in zip(
            test.index, actual_prices, predicted_prices, strict=True
        )
    ]
    metric_payload = evaluate_predictions(
        test["Target_Next_Day_Return"].to_numpy(dtype=float),
        predicted_returns,
        actual_prices,
        predicted_prices,
    )
    closing_metrics = metric_payload["closing_price"]
    metrics = {
        "mae": closing_metrics["mae"],
        "rmse": closing_metrics["rmse"],
        "r2": closing_metrics["r2"],
        "mape_percent": closing_metrics["mape_percent"],
        "unit": "closing-price currency units",
        "closing_price": closing_metrics,
        "daily_return": metric_payload["daily_return"],
        "evaluation_start": test.index[0].date().isoformat(),
        "evaluation_end": test.index[-1].date().isoformat(),
        "sample_count": len(test),
    }
    return metrics, evaluation_data


def forecast_next_trading_day(ticker: str, market: str, historical_period: str) -> dict[str, Any]:
    """Fetch real history and return a next-session forecast."""

    normalized_ticker = ticker.strip().upper()
    _validate_market_ticker(normalized_ticker, market)
    end = date.today() + timedelta(days=1)
    start = _period_start(historical_period, end)

    try:
        raw_data = get_historical_data(normalized_ticker, start, end)
        cleaned_data = clean_stock_data(raw_data)
        features = build_feature_dataset(cleaned_data, drop_incomplete=False)
    except (
        DataValidationError,
        ForecastDataError,
        KeyError,
        StockDataError,
        TypeError,
        ValueError,
    ) as error:
        raise ForecastDataError(
            f"Unable to retrieve or prepare historical data for {normalized_ticker}."
        ) from error

    model, feature_columns = _load_model()
    missing_columns = [column for column in feature_columns if column not in features.columns]
    if missing_columns:
        raise ModelArtifactError(
            f"Feature pipeline is missing model columns: {', '.join(missing_columns)}."
        )
    latest = features.dropna(subset=feature_columns).tail(1)
    if latest.empty:
        raise ForecastDataError(
            "Insufficient historical data to calculate a complete forecast feature row."
        )

    try:
        predicted_return = float(model.predict(latest[feature_columns])[0])
    except (ValueError, TypeError, IndexError) as error:
        raise PredictionServiceError("The trained model could not generate a forecast.") from error
    latest_close = float(latest["Close"].iloc[0])
    predicted_close = convert_return_to_price(latest_close, predicted_return)
    if not np.isfinite(predicted_close) or not np.isfinite(predicted_return):
        raise PredictionServiceError("The model returned a non-finite forecast.")

    metrics, evaluation_data = _evaluate_saved_model(model, features, feature_columns)
    historical_data = [
        {
            "date": index.date().isoformat(),
            "actual": float(row["Close"]),
        }
        for index, row in cleaned_data.iterrows()
    ]
    return {
        "ticker": normalized_ticker,
        "market": market,
        "latest_available_closing_price": latest_close,
        "predicted_next_trading_day_closing_price": predicted_close,
        "predicted_percentage_return": predicted_return * 100,
        "last_available_trading_date": latest.index[0].date().isoformat(),
        "forecast_target_description": "Predicted closing price for the next available trading session.",
        "model_name": _MODEL_NAME,
        "historical_data": historical_data,
        "forecast_data": [
            {
                "date": "Next trading session",
                "predicted": predicted_close,
                "is_forecast": True,
            }
        ],
        "evaluation_data": evaluation_data,
        "metrics": metrics,
    }


def reset_model_cache() -> None:
    """Clear the cached model, primarily for tests and controlled reloads."""

    global _MODEL, _FEATURE_COLUMNS
    with _MODEL_LOCK:
        _MODEL = None
        _FEATURE_COLUMNS = None
