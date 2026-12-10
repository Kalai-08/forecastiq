import numpy as np
import pandas as pd

# repeat previous 7 days sales pattern 
def naive_forecast(train: pd.Series, horizon: int) -> np.ndarray:  # horizon : used to predict future days
    last7 = np.asarray(train.iloc[-7:], float)
    return np.tile(last7, int(np.ceil(horizon / 7)))[:horizon]  # np.tile(last7, 2) : repeat 2 times 

# use previous sales avg for future prediction 
def moving_average_forecast(train: pd.Series, horizon: int, window: int = 7) -> np.ndarray:
    return np.full(horizon, float(train.iloc[-window:].mean()))