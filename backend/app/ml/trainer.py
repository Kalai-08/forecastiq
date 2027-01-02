# linear_lag_forecast function : can't use the trained model after the function end
# so here we traied the model (fit()) and use the already trained model to generate predictions (forecast())

from dataclasses import dataclass

import pandas as pd

from app.ml.metrics import mae
from app.ml.split import time_split
from app.ml.features import MIN_HISTORY
from app.ml.baselines import SeasonalNaiveForecaster
from app.ml.regression import LinearLagForecaster

TEST_DAYS = 28
MIN_TRAIN_ROWS = 60
MIN_SERIES_DAYS = TEST_DAYS + MIN_HISTORY + MIN_TRAIN_ROWS

class NotEnoughData(ValueError):
    pass
        
@dataclass
class TrainResult:
    model: LinearLagForecaster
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
    check = LinearLagForecaster().fit(train)  # temp model train
    model_mae = mae(test, check.predict(TEST_DAYS))
    # Baseline is seasonal_naive_7 (repeat last week), not naive_last (repeat yesterday):
    # shop sales follow a weekly pattern, so it is the harder baseline to beat.
    baseline_mae = mae(test, SeasonalNaiveForecaster(7).fit(train).predict(TEST_DAYS))
    final = LinearLagForecaster().fit(series)
    return TrainResult(final, model_mae, baseline_mae, final.train_rows)