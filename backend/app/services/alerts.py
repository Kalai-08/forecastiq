from pathlib import Path 
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AlertStatus, Alert, Product
from app.services.alert_rules import check_stock
from app.services.forecasting import forecast_shop
from app.services.training import MODEL_DIR

def refresh_alerts(
        db: Session,
        shop_id: int,
        lead_days: int = 3,
        warning_days: int = 14,
        model_dir: Path = MODEL_DIR,
) -> list[Alert]:

    changed = []

    # check whether the product is in db 
    for fc in forecast_shop(db, shop_id, model_dir=model_dir):
        product = db.get(Product, fc.product_id)
        if product is None or product.shop_id != shop_id:
            continue
        
        # check whether the stock alert is needed or not
        result = check_stock(fc.product, fc.dates, fc.units, product.current_stock or 0, lead_days=lead_days, warning_days=warning_days)
        if result is None:
            continue

        # check whether the alert is already exists or not 
        existing = list(db.scalars(
            select(Alert).where(
                Alert.shop_id == shop_id, 
                Alert.product_id == fc.product_id
                )
        ))

        if any(a.stockout_date == result.stockout_date
               and a.status != AlertStatus.open.value
               for a in existing):
            continue

        # next() returns the first matching alert
        alert = next((a for a in existing if a.status == AlertStatus.open.value), None)

        if alert is None:
            alert = Alert(shop_id=shop_id, product_id=fc.product_id)
            db.add(alert)

        alert.severity = result.severity
        alert.message = result.message
        alert.stockout_date = result.stockout_date
        alert.reorder_by = result.reorder_by
        changed.append(alert)

    db.commit()
    return changed
        
