# linear_lag_forecast function : can't use the trained model after the function end
# so here we traied the model (fit()) and use the already trained model to generate predictions (forecast())

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.ml.metrics import mae
from app.ml.split import time_split
from app.ml.features import MIN_HISTORY, build_training_set, feature_row
from app.ml.models import seasonal_naive_forecast 

TEST_DAYS = 28
MIN_TRAIN_ROWS = 60
MIN_SERIES_DAYS = TEST_DAYS + MIN_HISTORY + MIN_TRAIN_ROWS

class NotEnoughData(ValueError):
    pass

class LagModel:
    algorithm = "linear_lags"

    def __init__(self):
        self.model = None
        self.columns = None
        self.history = None
        self.train_rows = 0

    def fit(self, series: pd.Series) -> "LagModel":  # series: daily sales data of a product
        X, y = build_training_set(series)
        self.columns = list(X.columns)
        self.model = LinearRegression().fit(X, y)
        self.history = series.iloc[-MIN_HISTORY:].copy()
        self.train_rows = len(y)
        return self

    def forecast(self, horizon: int) -> np.ndarray:  # horizon: count of future days to predict
        history  = self.history.copy()  # here we add predictions also
        last_date = history.index[-1]
        preds = []

        for step in range(1, horizon + 1):
            date = last_date + pd.Timedelta(days=step)
            x = pd.DataFrame([feature_row(history, date)])[self.columns]
            yhat = max(0.0, float(self.model.predict(x)[0]))
            history.loc[date] = yhat 
            preds.append(yhat)
        return np.array(preds)
        
@dataclass
class TrainResult:
    model: LagModel
    mae: float
    baseline_mae: float
    train_rows: int

    @property
    def skill(self) -> float:
        if self.baseline_mae == 0:
            return 0.0
        return 1 - self.mae / self.baseline_mae

def train_product(series: pd.Series) -> TrainResult:
    if len(series) < MIN_SERIES_DAYS:
        raise NotEnoughData(
            f"Need at least {MIN_SERIES_DAYS} days of sales, got {len(series)}"
        )
    
    train, test = time_split(series, TEST_DAYS)
    check = LagModel().fit(train)  # temp model train
    model_mae = mae(test, check.forecast(TEST_DAYS))
    # Baseline is seasonal_naive_7 (repeat last week), not naive_last (repeat yesterday):
    # shop sales follow a weekly pattern, so it is the harder baseline to beat.
    baseline_mae = mae(test, seasonal_naive_forecast(train, TEST_DAYS))
    final = LagModel().fit(series)
    return TrainResult(final, model_mae, baseline_mae, final.train_rows)