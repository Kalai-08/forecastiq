import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.ml.features import build_training_set, feature_row
from app.ml.baselines import SeasonalNaiveForecaster, MovingAverageForecaster

# repeat previous 7 days sales pattern 
def seasonal_naive_forecast(train: pd.Series, horizon: int) -> np.ndarray:  # horizon : used to predict future days
    return SeasonalNaiveForecaster(7).fit(train).predict(horizon)

# use previous sales avg for future prediction 
def moving_average_forecast(train: pd.Series, horizon: int, window: int = 7) -> np.ndarray:
    return MovingAverageForecaster(window).fit(train).predict(horizon)

def linear_lag_forecast(train: pd.Series, horizon: int) -> np.ndarray:
    X, y = build_training_set(train)
    model = LinearRegression().fit(X, y)

    history = train.copy()
    preds = []
    for step in range(1, horizon + 1):
        date = train.index[-1] + pd.Timedelta(days=step)
        x = pd.DataFrame([feature_row(history, date)])
        yhat = max(0.0, float(model.predict(x)[0]))    
        history.loc[date] = yhat                       
        preds.append(yhat)
    return np.array(preds)