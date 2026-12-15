"""XGBoost return-forecasting model construction."""

from typing import Any

from xgboost import XGBRegressor


DEFAULT_MODEL_CONFIG: dict[str, Any] = {
    "objective": "reg:squarederror",
    "n_estimators": 300,
    "max_depth": 4,
    "learning_rate": 0.03,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "min_child_weight": 3,
    "reg_alpha": 0.0,
    "reg_lambda": 1.0,
    "random_state": 42,
    "n_jobs": 1,
}


def create_xgboost_model(
    config: dict[str, Any] | None = None,
) -> XGBRegressor:
    """Create a reproducible XGBoost regressor from a configuration mapping."""

    model_config = {**DEFAULT_MODEL_CONFIG, **(config or {})}
    return XGBRegressor(**model_config)
