import datetime as dt
from dataclasses import dataclass
from pathlib import Path

import joblib
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ModelVersion, Product
from app.services.training import MODEL_DIR 

@dataclass
class ProductForecast:
    product_id: int
    product: str
    model_version: int 
    dates: list[dt.date]
    units: list[float]

def load_model(version: ModelVersion, model_dir: Path=MODEL_DIR):
    root = model_dir.resolve()
    path = (root / version.artifact_path).resolve()  # artifact_path means address of saved model
    if not path.is_relative_to(root):
        raise ValueError(f"artifact path escapes the model folder: {version.artifact_path}")
    return joblib.load(path)

def forecast_shop(db: Session, shop_id: int, horizon: int = 28, model_dir: Path = MODEL_DIR) -> list[ProductForecast]:
    rows = db.execute(
        select(
            ModelVersion, Product.name
        ).join(
            Product, Product.id == ModelVersion.product_id
        ).where(
            ModelVersion.shop_id == shop_id, ModelVersion.is_active.is_(True)
        ).order_by(
            ModelVersion.product_id
        )
    ).all()

    forecasts = []
    for version, product_name in rows:
        model = load_model(version, model_dir)
        last_day = model.history.index[-1]
        dates = [(last_day + dt.timedelta(days=i)).date() for i in range(1, horizon + 1)]
        forecasts.append(
            ProductForecast(
                product_id=version.product_id,
                product=product_name,
                model_version=version.version,
                dates=dates,
                units=[float(x) for x in model.predict(horizon)]
            )
        )
    return forecasts
    