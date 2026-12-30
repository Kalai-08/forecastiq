# MAE – Mean Absolute Error
# MAPE – Mean Absolute Percentage Error

import pandas as pd
from app.ml.metrics import mae, mape 

def rolling_origin_splits(series: pd.Series, test_days: int = 28, n_windows: int = 6, min_train: int = 1):
    if len(series) - n_windows * test_days < min_train:
        raise ValueError(f"{len(series)} days is too short for {n_windows} windows of {test_days} days with at least {min_train} training days")
    splits = []
    for w in range(n_windows - 1, -1, -1):
        end = len(series) - w * test_days
        splits.append((series.iloc[: end - test_days], series.iloc[end - test_days : end]))
    return splits