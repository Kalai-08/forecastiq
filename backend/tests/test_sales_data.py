import pandas as pd

from app.services.sales_data import load_sales, product_series
from app.services.sales_import import import_sales


def _clean(rows):
    df = pd.DataFrame(rows, columns=["date", "product", "units_sold"])
    df["date"] = pd.to_datetime(df["date"]).dt.date
    return df


def test_load_sales_only_returns_that_shop(db_session):
    import_sales(db_session, 1, _clean([("2024-01-01", "Bread", 5)]))
    import_sales(db_session, 2, _clean([("2024-01-01", "Milk", 9)]))

    df = load_sales(db_session, 1)
    assert list(df["product"]) == ["Bread"]


def test_product_series_fills_missing_days_with_zero(db_session):
    import_sales(db_session, 1, _clean([
        ("2024-01-01", "Bread", 5),
        ("2024-01-04", "Bread", 7),
    ]))
    df = load_sales(db_session, 1)
    s = product_series(df, int(df["product_id"].iloc[0]))

    assert list(s) == [5.0, 0.0, 0.0, 7.0]