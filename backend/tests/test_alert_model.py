import datetime as dt

from sqlalchemy import select

from app.models import Alert, AlertStatus, Product, Shop


def test_new_alert_starts_open(db_session):
    shop = Shop(name="Tea Kadai")
    db_session.add(shop)
    db_session.flush()
    product = Product(shop_id=shop.id, name="Tea")
    db_session.add(product)
    db_session.flush()

    db_session.add(Alert(
        shop_id=shop.id, product_id=product.id, severity="warning", message="Tea runs out",
        stockout_date=dt.date(2025, 1, 10), reorder_by=dt.date(2025, 1, 7),
    ))
    db_session.commit()

    alert = db_session.scalars(select(Alert)).one()
    assert alert.status == AlertStatus.open.value
    assert alert.created_at is not None