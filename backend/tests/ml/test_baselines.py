import pandas as pd
import numpy as np

from app.ml.baselines import NaiveForecaster, SeasonalNaiveForecaster
from app.ml.backtest import evaluate_model

data = pd.Series(np.tile([10,10,10,10,10,30,30], 8))

train, test = data.iloc[:-28], data.iloc[-28:]

def test_naiveforecaster():
    mae, _ = evaluate_model(NaiveForecaster(), train, test)
    assert mae > 0

def test_seasonalnaiveforecaster():
    mae, _ = evaluate_model(SeasonalNaiveForecaster(), train, test)
    assert mae == 0
