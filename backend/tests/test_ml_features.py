import numpy as np
import pandas as pd

from app.ml.features import feature_row
from app.ml.regression import LinearLagForecaster


def make_series(n=120):
    idx = pd.date_range("2025-01-01", periods=n)
    return pd.Series(np.arange(n, dtype=float), index=idx)


def test_lag_values_are_correct():
    s = make_series()
    row = feature_row(s, s.index[60])
    assert row["lag_1"] == s.iloc[59]
    assert row["lag_7"] == s.iloc[53]
    assert row["lag_28"] == s.iloc[32]


def test_features_ignore_today_and_future():
    s = make_series()
    date = s.index[60]
    before = feature_row(s, date)
    s2 = s.copy()
    s2.iloc[60:] = 9999           
    assert feature_row(s2, date) == before     


def test_forecast_length_and_non_negative():
    s = make_series()
    pred = LinearLagForecaster().fit(s).predict(14)
    assert len(pred) == 14
    assert (pred >= 0).all()