import numpy as np
import pandas as pd

LAGS = (1, 7, 14, 28)
MIN_HISTORY = max(LAGS)


def feature_row(history: pd.Series, date: pd.Timestamp) -> dict:
    day = pd.Timedelta(days=1)  # used to create time duration 
    row = {
        f"lag_{k}": float(history.loc[date - k * day]) 
        for k in LAGS
    }
    last7 = history.loc[date - 7 * day : date - day]
    row["roll_mean_7"] = float(last7.mean())
    row["roll_std_7"] = float(last7.std())
    for d in range(1, 7):                       
        row[f"dow_{d}"] = int(date.day_of_week == d)
    return row


def build_training_set(s: pd.Series) -> tuple[pd.DataFrame, np.ndarray]:
    rows, ys = [], []
    for date in s.index[MIN_HISTORY:]:
        rows.append(feature_row(s, date))
        ys.append(float(s.loc[date]))
    return pd.DataFrame(rows), np.array(ys)