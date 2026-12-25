import pandas as pd

from app.ml.split import split_by_time
from app.ml.synthetic import make_sales

df = make_sales(3, 365, 42)

def test_same_testing_data_for_each_product():
    _, test_a = split_by_time(df[df["product_id"] == "P0"])
    _, test_b = split_by_time(df[df["product_id"] == "P1"])
    _, test_c = split_by_time(df[df["product_id"] == "P2"])

    assert len(test_a) == len(test_b) == 28
    assert len(test_c) == len(test_b) == 28

def test_train_and_test_period():
    train_a, test_a = split_by_time(df[df["product_id"] == "P0"])

    assert max(train_a["date"]) < min(test_a["date"])

def test_days_not_overlap():
    train_a, test_a = split_by_time(df[df["product_id"] == "P0"])

    assert set(train_a["date"]).isdisjoint(set(test_a["date"]))