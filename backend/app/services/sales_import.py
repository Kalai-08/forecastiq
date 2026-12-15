# used to avoid duplicate records, if the data is already exist skip that or if it's diff update that and insert new sales 
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Product, Sale

# import class data 
@dataclass
class ImportResult:
    rows: int
    inserted: int 
    updated: int 
    products: list[str]

def import_sales(db: Session, shop_id: int, clean: pd.DataFrame) -> ImportResult:
    names = sorted(clean["product"].unique()) # discover unique products
    
    # find existing products
    products = {
        p.name: p 
        for p in db.scalars(
            select(Product).where(
                Product.shop_id == shop_id,
                Product.name.in_(names)
            )
        )
    }

    # create missing products
    for name in names:
        if name not in products:
            products[name] = Product(shop_id = shop_id, name = name)
            db.add(products[name])
    db.flush()  # new products get their own ids 

    # find existing sales
    existing = {
        (s.product_id, s.date): s 
        for s in db.scalars(
            select(Sale).where(
                Sale.shop_id == shop_id,
                Sale.product_id.in_([p.id for p in products.values()])
            )
        )
    }

    inserted = updated = 0
    for row in clean.itertuples(index=False):  # iterate every rows in df
        product_id = products[row.product].id 
        units = int(row.units_sold)
        sale = existing.get((product_id, row.date))

        # check new sale or update
        if sale is None:
            db.add(Sale(
                shop_id = shop_id,
                product_id = product_id,
                date = row.date,
                units_sold = units
            ))
            inserted += 1
        elif sale.units_sold != units:
            sale.units_sold = units
            updated += 1

        db.commit()
        return ImportResult(
            rows = len(clean),
            inserted = inserted,
            updated = updated,
            products = names 
        )

