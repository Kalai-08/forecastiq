import pandas as pd

from app.ml.metrics import mae, mape
from app.ml.split import time_split
from app.ml.baselines import SeasonalNaiveForecaster, MovingAverageForecaster


def test_mae_and_mape_known_example():
    assert mae([10, 20], [8, 25]) == 3.5
    assert mape([10, 20], [8, 25]) == 22.5


def test_mape_ignores_zero_actuals():
    assert mape([0, 10], [5, 8]) == 20.0


def test_time_split_keeps_order():
    s = pd.Series(range(100))
    train, test = time_split(s, 28)
    assert len(train) == 72 and len(test) == 28
    assert train.index.max() < test.index.min()


def test_naive_repeats_last_week():
    s = pd.Series(range(30))
    pred = SeasonalNaiveForecaster().fit(s).predict(10)
    assert list(pred[:7]) == list(range(23, 30))
    assert len(pred) == 10


def test_moving_average_is_mean_of_window():
    s = pd.Series([1, 2, 3, 4, 5, 6, 7])
    assert list(MovingAverageForecaster(7).fit(s).predict(3)) == [4.0, 4.0, 4.0]

def test_baselines_need_enough_history():
    import pytest
    with pytest.raises(ValueError):
        SeasonalNaiveForecaster().fit(pd.Series([1.0, 2.0, 3.0])).predict(7)
    with pytest.raises(ValueError):
        MovingAverageForecaster(7).fit(pd.Series([1.0, 2.0, 3.0])).predict(3)

def test_moving_average_uses_the_window_argument():
    s = pd.Series(range(1, 61), dtype=float)
    assert MovingAverageForecaster(3).fit(s).predict(1) == 59.0
    assert MovingAverageForecaster(28).fit(s).predict(1) == 46.5