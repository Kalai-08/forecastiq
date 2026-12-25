import math
import numpy as np
import pandas as pd

# Stop early if history has fewer than min_length values.
def _check(history: pd.Series, min_length: int = 1) -> pd.Series:
    if len(history) < min_length:
        raise ValueError(
            f"History needs at least {min_length} values, got {len(history)}."
        )
    return history


# Naive: repeat the last value for every future day.
class NaiveForecaster:
    # Remember the history (must not be empty).
    def fit(self, history: pd.Series) -> "NaiveForecaster":
        self.history = _check(history)
        return self

    # Last value, repeated horizon times.
    def predict(self, horizon: int) -> np.ndarray:
        last_value = self.history.iloc[-1]
        return np.repeat(last_value, horizon)


# Seasonal naive: next Saturday = last Saturday (same day last week).
class SeasonalNaiveForecaster:
    # seasonal_length = 7 means one week.
    def __init__(self, seasonal_length: int = 7):
        self.seasonal_length = seasonal_length

    # Keep only the last season, need at least one full season.
    def fit(self, history: pd.Series) -> "SeasonalNaiveForecaster":
        history = _check(history, self.seasonal_length)
        self.history = history.iloc[-self.seasonal_length:]
        return self

    # Tile the season, then cut to exactly horizon (works for 3, 10, 28 too).
    def predict(self, horizon: int) -> np.ndarray:
        repeat = math.ceil(horizon / self.seasonal_length)
        forecast = np.tile(self.history.to_numpy(), repeat)
        return forecast[:horizon]


# Moving average: repeat the mean of the last k values.
class MovingAverageForecaster:
    # k = window size, default 7 days.
    def __init__(self, k: int = 7):
        self.k = k

    # Remember the history, need at least k values.
    def fit(self, history: pd.Series) -> "MovingAverageForecaster":
        history = _check(history, self.k)
        self.history = history
        return self

    # Mean of the last k values, repeated horizon times.
    def predict(self, horizon: int) -> np.ndarray:
        window = self.history.iloc[-self.k:]
        return np.repeat(window.mean(), horizon)
