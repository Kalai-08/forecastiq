import numpy as np
import pandas as pd
from sqlalchemy import select

from app.models import Alert, AlertStatus, Product
from app.services.alerts import refresh_alerts
from app.services.sales_import import import_sales
from app.services.training import train_shop

WEEKLY = [10, 12, 11, 13, 20, 30, 25]


def _sales(product, days=200):
    idx = pd.date_range("2024-01-01", periods=days, freq="D")
    rng = np.random.default_rng(0)
    values = np.asarray(WEEKLY, float)[idx.day_of_week] + rng.normal(0, 1.5, days)
    values = np.clip(values, 0, None).round()
    return pd.DataFrame({"date": idx.date, "product": product, "units_sold": values.astype(int)})


def _setup(db, tmp_path, stock):
    import_sales(db, 1, _sales("Bread"))
    train_shop(db, 1, model_dir=tmp_path)
    product = db.scalars(select(Product)).one()
    product.current_stock = stock
    db.commit()
    return product


def _alerts(db):
    return list(db.scalars(select(Alert).order_by(Alert.id)))


def test_low_stock_creates_one_open_alert(db_session, tmp_path):
    _setup(db_session, tmp_path, stock=50)

    refresh_alerts(db_session, 1, model_dir=tmp_path)

    (alert,) = _alerts(db_session)
    assert alert.status == AlertStatus.open.value
    assert alert.severity in {"critical", "warning"} and "Bread" in alert.message


def test_plenty_of_stock_creates_no_alert(db_session, tmp_path):
    _setup(db_session, tmp_path, stock=100000)

    assert refresh_alerts(db_session, 1, model_dir=tmp_path) == []
    assert _alerts(db_session) == []


def test_running_twice_does_not_duplicate(db_session, tmp_path):
    _setup(db_session, tmp_path, stock=50)

    refresh_alerts(db_session, 1, model_dir=tmp_path)
    refresh_alerts(db_session, 1, model_dir=tmp_path)

    assert len(_alerts(db_session)) == 1


def test_acknowledged_alert_is_not_recreated(db_session, tmp_path):
    _setup(db_session, tmp_path, stock=50)
    refresh_alerts(db_session, 1, model_dir=tmp_path)
    _alerts(db_session)[0].status = AlertStatus.acknowledged.value
    db_session.commit()

    refresh_alerts(db_session, 1, model_dir=tmp_path)

    (alert,) = _alerts(db_session)
    assert alert.status == AlertStatus.acknowledged.value


def test_open_alert_is_updated_when_stock_changes(db_session, tmp_path):
    product = _setup(db_session, tmp_path, stock=50)
    refresh_alerts(db_session, 1, model_dir=tmp_path)
    first_date = _alerts(db_session)[0].stockout_date

    product.current_stock = 300
    db_session.commit()
    refresh_alerts(db_session, 1, model_dir=tmp_path)

    (alert,) = _alerts(db_session)
    assert alert.stockout_date > first_date