import numpy as np
from numpy.typing import ArrayLike

def _check(y_true: ArrayLike, y_pred: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    """Convert both inputs to float arrays; reject empty or unequal lengths."""
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)

    if len(y_true) == 0 or len(y_pred) == 0:
        raise ValueError ("There must be at least one data point in each")

    if len(y_true) != len(y_pred):
        raise ValueError ("y_true and y_pred must be equal in size.")

    return y_true, y_pred

def mae(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Mean absolute error, in units sold."""
    y_true, y_pred = _check(y_true, y_pred)
    abs_diff = np.abs(y_true - y_pred)
    return float(np.mean(abs_diff))

def wape(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Total absolute error divided by total actual sales, in percent.

    Returns nan when total actual sales is zero (division by zero).
    """
    y_true, y_pred = _check(y_true, y_pred)
    total_sum = np.sum(y_true)
    total_abs_diff = np.sum(np.abs(y_true - y_pred))

    if total_sum == 0:
        return np.nan

    return float(total_abs_diff / total_sum * 100)

def mape(y_true: ArrayLike, y_pred: ArrayLike) -> float:
    """Mean absolute percentage error, in percent.

    Days with zero actual sales are skipped, because the percentage error
    would divide by zero. Returns nan when every actual value is zero.
    """
    y_true, y_pred = _check(y_true, y_pred)

    mask = y_true != 0
    final_y_true = y_true[mask]
    final_y_pred = y_pred[mask]

    if len(final_y_true) == 0:
        return np.nan

    return float(np.mean(np.abs(final_y_true - final_y_pred) / final_y_true) * 100)