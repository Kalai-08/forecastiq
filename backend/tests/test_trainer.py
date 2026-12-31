import joblib
import numpy as np
import pandas as pd
import pytest

from app.ml.models import linear_lag_forecast
from app.ml.trainer import MIN_SERIES_DAYS, NotEnoughData, train_product
from app.ml.regression import LinearLagForecaster

def make_series(days=200, seed=0):
    idx = pd.date_range("2024-01-01", periods=days, freq="D")
    rng = np.random.default_rng(seed)
    weekly = np.array([10, 12, 11, 13, 20, 30, 25], float)
    values = weekly[idx.day_of_week] + rng.normal(0, 1, days)
    return pd.Series(np.clip(values, 0, None).round(), index=idx)


def test_LinearLagForecaster_matches_existing_function():
    s = make_series()
    assert np.allclose(LinearLagForecaster().fit(s).predict(28), linear_lag_forecast(s, 28))


def test_forecast_length_and_never_negative():
    preds = LinearLagForecaster().fit(make_series()).predict(28)
    assert len(preds) == 28
    assert (preds >= 0).all()


def test_joblib_roundtrip_gives_same_forecast(tmp_path):
    model = LinearLagForecaster().fit(make_series())
    path = tmp_path / "m.joblib"
    joblib.dump(model, path)
    assert np.allclose(model.predict(14), joblib.load(path).predict(14))


def test_train_product_beats_naive_on_weekly_pattern():
    result = train_product(make_series())
    assert result.mae < result.baseline_mae
    assert result.skill > 0
    assert result.train_rows == 200 - 28


def test_too_little_data_is_rejected():
    with pytest.raises(NotEnoughData):
        train_product(make_series(days=MIN_SERIES_DAYS - 1))