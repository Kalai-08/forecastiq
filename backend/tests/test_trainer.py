import joblib
import numpy as np
import pandas as pd
import pytest

from app.ml.models import linear_lag_forecast
from app.ml.trainer import MIN_SERIES_DAYS, LagModel, NotEnoughData, train_product


def make_series(days=200, seed=0):
    idx = pd.date_range("2024-01-01", periods=days, freq="D")
    rng = np.random.default_rng(seed)
    weekly = np.array([10, 12, 11, 13, 20, 30, 25], float)
    values = weekly[idx.day_of_week] + rng.normal(0, 1, days)
    return pd.Series(np.clip(values, 0, None).round(), index=idx)


def test_lagmodel_matches_existing_function():
    s = make_series()
    assert np.allclose(LagModel().fit(s).forecast(28), linear_lag_forecast(s, 28))


def test_forecast_length_and_never_negative():
    preds = LagModel().fit(make_series()).forecast(28)
    assert len(preds) == 28
    assert (preds >= 0).all()


def test_joblib_roundtrip_gives_same_forecast(tmp_path):
    model = LagModel().fit(make_series())
    path = tmp_path / "m.joblib"
    joblib.dump(model, path)
    assert np.allclose(model.forecast(14), joblib.load(path).forecast(14))


def test_train_product_beats_naive_on_weekly_pattern():
    result = train_product(make_series())
    assert result.mae < result.baseline_mae
    assert result.skill > 0
    assert result.train_rows == 200 - 28


def test_too_little_data_is_rejected():
    with pytest.raises(NotEnoughData):
        train_product(make_series(days=MIN_SERIES_DAYS - 1))