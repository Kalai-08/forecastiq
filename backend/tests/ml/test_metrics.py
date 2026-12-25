import pytest
import pandas as pd
import math

from app.ml.metrics import mae, mape, wape

y_true = pd.Series([10, 40])
y_pred = pd.Series([12, 36])


def test_mae():
    assert mae(y_true, y_pred) == pytest.approx(3.0)


def test_mape():
    assert mape(y_true, y_pred) == pytest.approx(15.0)


def test_wape():
    assert wape(y_true, y_pred) == pytest.approx(12.0)

test_y_true = pd.Series([10, 0, 0, 20])
test_y_pred = pd.Series([15, 0, 0, 16])

def test_few_zeros_mape():
    assert mape(test_y_true, test_y_pred) == pytest.approx(35.0)

def test_all_zero_mape():
    assert math.isnan(mape(pd.Series([0,0,0]), pd.Series([0,0,0])))

def test_empty_input():
    with pytest.raises(ValueError):
        mae([], [])

def test_mismatching_input_length():
    with pytest.raises(ValueError):
        mae(pd.Series([1, 2, 3]), pd.Series([0, 2]))