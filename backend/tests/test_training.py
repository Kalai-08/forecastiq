import joblib
import numpy as np
import pandas as pd
from sqlalchemy import select

from app.models import ModelVersion
from app.services.sales_import import import_sales
from app.services.training import train_shop


def _sales(product, days, pattern, start="2024-01-01", seed=0):
    idx = pd.date_range(start, periods=days, freq="D")
    rng = np.random.default_rng(seed)
    values = np.asarray(pattern, float)[idx.day_of_week] + rng.normal(0, 1, days)
    return pd.DataFrame({
        "date": idx.date,
        "product": product,
        "units_sold": np.clip(values, 0, None).round().astype(int),
    })


WEEKLY = [10, 12, 11, 13, 20, 30, 25]


def _versions(db, shop_id=1):
    return list(db.scalars(
        select(ModelVersion).where(ModelVersion.shop_id == shop_id).order_by(ModelVersion.version)
    ))


def test_trains_saves_file_and_records_version(db_session, tmp_path):
    import_sales(db_session, 1, _sales("Bread", 200, WEEKLY))

    summary = train_shop(db_session, 1, model_dir=tmp_path)

    assert [s.status for s in summary] == ["trained"]
    row = _versions(db_session)[0]
    assert row.version == 1 and row.is_active is True
    assert row.artifact_path.endswith("v1.joblib") and not row.artifact_path.startswith("/")
    model = joblib.load(tmp_path / row.artifact_path)
    assert len(model.forecast(28)) == 28


def test_second_run_makes_v2_the_only_active(db_session, tmp_path):
    import_sales(db_session, 1, _sales("Bread", 200, WEEKLY))
    train_shop(db_session, 1, model_dir=tmp_path)
    train_shop(db_session, 1, model_dir=tmp_path)

    v1, v2 = _versions(db_session)
    assert (v1.version, v1.is_active) == (1, False)
    assert (v2.version, v2.is_active) == (2, True)
    assert (tmp_path / v1.artifact_path).exists() and (tmp_path / v2.artifact_path).exists()


def test_product_with_too_little_data_is_skipped(db_session, tmp_path):
    import_sales(db_session, 1, pd.concat([
        _sales("Bread", 200, WEEKLY), _sales("Cake", 30, WEEKLY),
    ]))
    summary = {s.product: s for s in train_shop(db_session, 1, model_dir=tmp_path)}

    assert summary["Bread"].status == "trained"
    assert summary["Cake"].status == "skipped" and "116" in summary["Cake"].reason
    assert len(_versions(db_session)) == 1


def test_training_one_shop_does_not_touch_another(db_session, tmp_path):
    import_sales(db_session, 1, _sales("Bread", 200, WEEKLY))
    import_sales(db_session, 2, _sales("Milk", 200, WEEKLY))
    train_shop(db_session, 1, model_dir=tmp_path)

    assert len(_versions(db_session, 1)) == 1
    assert _versions(db_session, 2) == []


def test_model_that_does_not_beat_naive_is_saved_but_not_active(db_session, tmp_path):
    flat = _sales("Tea", 200, [10] * 7)
    flat["units_sold"] = 10  # constant sales: naive is already perfect
    import_sales(db_session, 1, flat)
    train_shop(db_session, 1, model_dir=tmp_path)

    row = _versions(db_session)[0]
    assert row.is_active is False
    assert (tmp_path / row.artifact_path).exists()