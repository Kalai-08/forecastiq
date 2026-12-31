import datetime as dt

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import select

from app.models import ModelVersion
from app.services.forecasting import forecast_shop, load_model
from app.services.sales_import import import_sales
from app.services.training import train_shop

WEEKLY = [10, 12, 11, 13, 20, 30, 25]


def _sales(product, days=200, start="2024-01-01", seed=0):
    idx = pd.date_range(start, periods=days, freq="D")
    rng = np.random.default_rng(seed)
    values = np.asarray(WEEKLY, float)[idx.day_of_week] + rng.normal(0, 1, days)
    return pd.DataFrame({
        "date": idx.date, "product": product,
        "units_sold": np.clip(values, 0, None).round().astype(int),
    })


def _trained(db, tmp_path, shop_id=1, product="Bread"):
    import_sales(db, shop_id, _sales(product))
    train_shop(db, shop_id, model_dir=tmp_path)


def test_forecast_starts_the_day_after_the_last_sale(db_session, tmp_path):
    _trained(db_session, tmp_path)

    [f] = forecast_shop(db_session, 1, horizon=28, model_dir=tmp_path)

    last_sale = dt.date(2024, 1, 1) + dt.timedelta(days=199)
    assert f.product == "Bread" and f.model_version == 1
    assert f.dates[0] == last_sale + dt.timedelta(days=1)
    assert f.dates == [f.dates[0] + dt.timedelta(days=i) for i in range(28)]
    assert len(f.units) == 28 and min(f.units) >= 0


def test_only_active_versions_are_used(db_session, tmp_path):
    _trained(db_session, tmp_path)
    for v in db_session.scalars(select(ModelVersion)):
        v.is_active = False
    db_session.commit()

    assert forecast_shop(db_session, 1, model_dir=tmp_path) == []


def test_each_shop_only_gets_its_own_forecast(db_session, tmp_path):
    _trained(db_session, tmp_path, shop_id=1, product="Bread")
    _trained(db_session, tmp_path, shop_id=2, product="Milk")

    assert [f.product for f in forecast_shop(db_session, 1, model_dir=tmp_path)] == ["Bread"]
    assert [f.product for f in forecast_shop(db_session, 2, model_dir=tmp_path)] == ["Milk"]


def test_path_outside_the_model_folder_is_refused(db_session, tmp_path):
    _trained(db_session, tmp_path)
    version = db_session.scalars(select(ModelVersion)).first()
    version.artifact_path = "../../evil.joblib"

    with pytest.raises(ValueError):
        load_model(version, tmp_path)