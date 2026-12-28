from app.ml.regression import LinearLagForecaster
from app.ml.baselines import SeasonalNaiveForecaster

import pandas as pd
import numpy as np

def test_fallback():
    dates = pd.date_range("2026-01-01", periods=30)
    values = np.tile([1,2,3,4,5],6)
    history = pd.Series(values, index=dates)
    Linearmodel = LinearLagForecaster().fit(history)

    assert isinstance(Linearmodel.fallback, SeasonalNaiveForecaster)
    assert Linearmodel.model is None
    assert np.array_equal(Linearmodel.predict(7), SeasonalNaiveForecaster().fit(history).predict(7))

def test_negative_value():
    dates = pd.date_range("2026-01-01", periods=100)
    values = np.tile([1,2,3,4,5],20)
    history = pd.Series(values, index=dates)
    Linearmodel = LinearLagForecaster().fit(history)

    results = Linearmodel.predict(28)
    assert len(results) == 28
    assert (results >= 0).all()