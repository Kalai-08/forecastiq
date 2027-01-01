import numpy as np
import pandas as pd

from app.ml.backtest import evaluate, summarize
from app.ml.synthetic import make_sales
from app.ml.baselines import NaiveForecaster
from app.services.sales_import import import_sales
from app.services.sales_data import load_sales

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
    assert list(spy.history) == list(sales["units_sold"].iloc[:72])

def test_backtest_accepts_load_sales_output(db_session):
    sales = pd.DataFrame({
        "date": pd.date_range("2025-01-01", periods=60).date,
        "product": "Bread",
        "units_sold": 10,
    })
    import_sales(db_session,1, sales)
    df= load_sales(db_session, 1)
    results = evaluate({"naive": NaiveForecaster()}, df)

    assert len(results) == 1

def test_model_gets_daily_dates_with_gaps_filled():
    sales = make_sales(1, 100, 42)
    sales = sales.drop(index=10) # leaving one gap
    spy = SpyModel()

    evaluate({"spy": spy}, sales)

    assert isinstance(spy.history.index, pd.DatetimeIndex)
    assert len(spy.history) == 72

def test_products_without_test_period_skipped():
    sales_1 = pd.DataFrame({
        "date": pd.date_range("2027-01-01", periods=100),
        "product_id": "product_1",
        "units_sold": 14
    })

    sales_2 = pd.DataFrame({
        "date": pd.date_range("2027-01-01", periods=60),
        "product_id": "product_2",
        "units_sold": 42
    })

    results = evaluate({"model":NaiveForecaster()}, pd.concat([sales_1, sales_2]))

    assert list(results["product_id"]) == ["product_1"]
    assert len(results.attrs["skipped"]) == 1

def test_window_function():
    sales = make_sales(1, 200, 42)
    results = evaluate({"Naive":NaiveForecaster()}, sales, n_windows=3)

    assert len(results) == 3
    assert list(results["window"]) == [1,2,3]
    assert results["mae"].nunique() > 1

class flat10:
    def fit(self, history) -> "flat10":
        self.history = history
        return self

    def predict(self, horizon: int) -> np.ndarray:
        return np.tile(10,horizon)

class flat0:
    def fit(self, history) -> "flat0":
        self.history = history
        return self

    def predict(self, horizon: int) -> np.ndarray:
        return np.tile(0,horizon)

def test_fake_models():
    data = pd.DataFrame({
        "date": pd.date_range("2027-01-01", periods=200),
        "product_id" : 1,
        "units_sold" : 10
    })

    results = evaluate({"flat10": flat10(), "flat0": flat0()}, data,  n_windows=3)
    final = summarize(results, baseline="flat0")

    assert final.loc["flat10","skill"] == 1
    assert final.loc["flat0","skill"] == 0
    assert final.loc["flat10","win_rate"] == 1

class SpyModel2:
    """Fake model that remembers what fit() was given."""

    def __init__(self):
        self.history = []

    def fit(self, history: pd.Series) -> "SpyModel":
        self.history.append(len(history))
        return self

    def predict(self, horizon: int) -> np.ndarray:
        return np.zeros(horizon)

def test_rolling_windows_never_see_test_data():
    sales = make_sales(1, 200, 42)
    spy2 = SpyModel2()
    results = evaluate({"spy2": spy2}, sales, n_windows= 3)

    assert spy2.history == [116, 144, 172]