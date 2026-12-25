import numpy as np
import pandas as pd

from app.ml.backtest import evaluate
from app.ml.synthetic import make_sales


class SpyModel:
    """Fake model that remembers what fit() was given."""

    def fit(self, history: pd.Series) -> "SpyModel":
        self.history = history
        return self

    def predict(self, horizon: int) -> np.ndarray:
        return np.zeros(horizon)


def test_model_never_sees_test_data():
    sales = make_sales(1, 100, 42)
    spy = SpyModel()

    evaluate({"spy": spy}, sales)

    assert len(spy.history) == 72
    assert list(spy.history) == list(sales["units"].iloc[:72])
