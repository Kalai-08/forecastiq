# MAE – Mean Absolute Error
# MAPE – Mean Absolute Percentage Error

import pandas as pd
from app.ml.metrics import mae, mape 

def time_split(series: pd.Series, test_days: int = 28):
    if not 0 < test_days < len(series):
        raise ValueError(f"test_days must be between 1 and {len(series) -1}, got {test_days}")
    return series.iloc[:-test_days], series.iloc[-test_days:]  # return remaining rows of test_days, return test_days


def rolling_origin_splits(series: pd.Series, test_days: int = 28, n_windows: int = 6, min_train: int = 1):
    if len(series) - n_windows * test_days < min_train:
        raise ValueError(f"{len(series)} days is too short for {n_windows} windows of {test_days} days with at least {min_train} training days")
    splits = []
    for w in range(n_windows - 1, -1, -1):
        end = len(series) - w * test_days
        splits.append((series.iloc[: end - test_days], series.iloc[end - test_days : end]))
    return splits