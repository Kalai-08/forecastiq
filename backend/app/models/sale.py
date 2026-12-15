import datetime as dt

from sqlalchemy import Integer, String, Date, UniqueConstraint, CheckConstraint,ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base 

class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (
        UniqueConstraint("shop_id", "product_id", "date"),
        CheckConstraint("units_sold >= 0", name = "units_sold_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(Integer, ForeignKey("shops.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("products.id", ondelete="CASCADE"), index=True)
    date: Mapped[dt.date] = mapped_column(Date)
    units_sold: Mapped[int] = mapped_column(Integer)