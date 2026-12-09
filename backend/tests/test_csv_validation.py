# assert :- test expected results 

from pathlib import Path

import pandas as pd

from app.services.csv_validation import clean_sales, validate_sales

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(FIXTURES / name, dtype=str, keep_default_na=False)


def test_good_file_has_no_errors():
    assert validate_sales(load("good.csv")) == []


def test_bad_file_reports_every_problem_with_row_number():
    errors = validate_sales(load("bad.csv"))
    assert [e.row for e in errors] == [3, 4, 5, 6]
    messages = " ".join(e.message for e in errors)
    assert "duplicate" in messages
    assert "invalid date" in messages
    assert "integer >= 0" in messages
    assert "product is empty" in messages


def test_wrong_columns_rejected():
    errors = validate_sales(pd.DataFrame({"day": ["2025-01-01"]}))
    assert len(errors) == 1
    assert "Columns must be exactly" in errors[0].message


def test_negative_units_rejected():
    df = pd.DataFrame({"date": ["2025-01-01"], "product": ["Milk"], "units_sold": ["-1"]})
    assert len(validate_sales(df)) == 1

# monkeypatch : used to change values or settings temporarily in the testing time (pytest feature)
def test_too_many_rows_rejected(monkeypatch):
    monkeypatch.setattr("app.services.csv_validation.MAX_ROWS", 2)
    errors = validate_sales(load("good.csv"))   # 3 rows
    assert len(errors) == 1
    assert "Too many rows" in errors[0].message


def test_clean_trims_converts_and_sorts():
    df = pd.DataFrame({
        "date": ["2025-01-02", "2025-01-01"],
        "product": [" Milk", "Milk "],
        "units_sold": ["5", "7"],
    })
    out = clean_sales(df)
    assert list(out["product"]) == ["Milk", "Milk"]
    assert list(out["units_sold"]) == [7, 5]
    assert str(out["date"].iloc[0]) == "2025-01-01"

def test_duplicate_after_trimming_is_caught():
    df = pd.DataFrame({
        "date": ["2025-01-01", "2025-01-01"],
        "product": ["Milk", "Milk "],
        "units_sold": ["5", "7"],
    })
    errors = validate_sales(df)
    assert [e.row for e in errors] == [3]