import pandas as pd
from sqlalchemy import select 
from sqlalchemy.orm import Session

from app.models import Product, Sale

def load_sales(db: Session, shop_id: int) -> pd.DataFrame:
    stmt = (
        select(
            Product.id.label("product_id"),
            Product.name.label("product"),
            Sale.date,
            Sale.units_sold,
        )
        .join(Sale, Sale.product_id == Product.id)
        .where(
            Product.shop_id == shop_id,
            Sale.shop_id == shop_id
        )
        .order_by(Product.id, Sale.date)
    )

    rows = db.execute(stmt).all()
    df = pd.DataFrame(rows, columns=["product_id", "product", "date", "units_sold"])
    df["date"] = pd.to_datetime(df["date"])
    return df 

# reindex: match exisiting series with any val
def product_series(df: pd.DataFrame, product_id: int) -> pd.Series:
    s = df[df["product_id"] == product_id].set_index("date")["units_sold"].astype(float)

    if s.empty:
        return s 

    full_days = pd.date_range(s.index.min(), s.index.max(), freq="D")  # D: Daily freq
    return s.reindex(full_days, fill_value=0.0)