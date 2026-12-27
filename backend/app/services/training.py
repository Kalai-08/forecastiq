import os 
from dataclasses import dataclass
from pathlib import Path

import joblib
from sqlalchemy import func, select, update 
from sqlalchemy.orm import Session

from app.ml.trainer import NotEnoughData, train_product 
from app.models import ModelVersion 
from app.services.sales_data import load_sales, product_series 

MODEL_DIR = Path(os.getenv("MODEL_DIR", "models"))

@dataclass
class TrainSummary:
    product: str 
    status: str 
    version: int | None = None
    mae: float | None = None
    baseline_mae: float | None = None 
    skill: float | None = None
    is_active: bool | None = None 
    reason: str | None = None 

def train_shop(db: Session, shop_id: int, model_dir: Path = MODEL_DIR) -> list[TrainSummary]:
    df = load_sales(db, shop_id)
    summaries: list[TrainSummary] = []
    products = df[["product_id", "product"]].drop_duplicates().itertuples(index=False)

    for product_id, product_name in products:
        product_id = int(product_id)
        try:
            result = train_product(product_series(df, product_id))
        except NotEnoughData as err:
            summaries.append(TrainSummary(product=product_name, status="skipped", reason=str(err)))
            continue

        last_version = db.scalar(
            select(func.max(ModelVersion.version)).where(
                ModelVersion.shop_id == shop_id,
                ModelVersion.product_id == product_id,
            )
        )

        version = (last_version or 0) + 1

        relative = Path(f"shop_{shop_id}") / f"product_{product_id}" / f"v{version}.joblib"
        target = model_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(result.model, target)

        make_active = result.skill > 0
        if make_active:
            db.execute(
                update(ModelVersion)
                .where(
                    ModelVersion.shop_id == shop_id,
                    ModelVersion.product_id == product_id,
                    ModelVersion.is_active.is_(True),
                )
                .values(is_active=False)
            )
        db.add(
            ModelVersion(
                shop_id=shop_id,
                product_id=product_id,
                version=version,
                algorithm=result.model.algorithm,
                train_rows=result.train_rows,
                mae=result.mae,
                baseline_mae=result.baseline_mae,
                artifact_path=relative.as_posix(),
                is_active=make_active,
            )
        )
        db.commit()
        summaries.append(
            TrainSummary(
                product=product_name, status="trained", version=version, mae=result.mae,
                baseline_mae=result.baseline_mae, skill=result.skill, is_active=make_active,
            )
        )
    return summaries