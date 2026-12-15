"""Chronological train, validation, and test splitting."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class TimeSeriesSplits:
    """Non-overlapping chronological datasets."""

    train: pd.DataFrame
    validation: pd.DataFrame
    test: pd.DataFrame


def chronological_split(
    data: pd.DataFrame,
    *,
    train_fraction: float = 0.6,
    validation_fraction: float = 0.2,
) -> TimeSeriesSplits:
    """Split rows chronologically without shuffling."""

    if not 0 < train_fraction < 1:
        raise ValueError("train_fraction must be between 0 and 1.")
    if not 0 < validation_fraction < 1:
        raise ValueError("validation_fraction must be between 0 and 1.")
    if train_fraction + validation_fraction >= 1:
        raise ValueError("Train and validation fractions must leave test rows.")
    if not data.index.is_monotonic_increasing:
        raise ValueError("Training data must be sorted chronologically.")

    train_end = int(len(data) * train_fraction)
    validation_end = int(len(data) * (train_fraction + validation_fraction))
    if train_end < 2 or validation_end <= train_end or validation_end >= len(data):
        raise ValueError("Insufficient rows for chronological train/validation/test splits.")
    return TimeSeriesSplits(
        train=data.iloc[:train_end].copy(),
        validation=data.iloc[train_end:validation_end].copy(),
        test=data.iloc[validation_end:].copy(),
    )


def expanding_validation_windows(
    data: pd.DataFrame,
    *,
    initial_train_size: int,
    validation_size: int,
    step_size: int | None = None,
) -> list[tuple[pd.DataFrame, pd.DataFrame]]:
    """Return expanding train windows followed by chronological validation windows."""

    if initial_train_size < 2 or validation_size < 1:
        raise ValueError("Window sizes must be positive and leave at least two training rows.")
    step = step_size or validation_size
    if step < 1:
        raise ValueError("step_size must be positive.")

    windows: list[tuple[pd.DataFrame, pd.DataFrame]] = []
    validation_start = initial_train_size
    while validation_start + validation_size <= len(data):
        validation_end = validation_start + validation_size
        windows.append(
            (data.iloc[:validation_start].copy(), data.iloc[validation_start:validation_end].copy())
        )
        validation_start += step
    return windows
