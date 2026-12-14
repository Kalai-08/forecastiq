# MAE – Mean Absolute Error
# MAPE – Mean Absolute Percentage Error

import numpy as np
import pandas as pd

def time_split(series: pd.Series, test_days: int = 28):
    return series.iloc[:-test_days], series.iloc[-test_days:]  # return remaining rows of test_days, return test_days

# np.array() : create new array
# np.asarray() : if possible reuse existing array
def mae(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return float(np.mean(np.abs(y_true - y_pred)))


def mape(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    mask = y_true != 0                      # MAPE breaks when y = 0
    if not mask.any():
        return float("nan")
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)

def rolling_origin_splits(series: pd.Series, test_days: int = 28, n_windows: int = 6):
    splits = []
    for w in range(n_windows - 1, -1, -1):
        end = len(series) - w * test_days
        splits.append((series.iloc[: end - test_days], series.iloc[end - test_days : end]))
    return splits