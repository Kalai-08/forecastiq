import datetime as dt
import enum

from sqlalchemy import Date, DateTime, String, Integer, ForeignKey, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

class AlertStatus(str, enum.Enum):
    open = "open"
    acknowledged = "acknowledged"
    dismissed = "dismissed"

class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (Index("ix_alerts_shop_id_status", "shop_id", "status"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(Integer, ForeignKey("shops.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("products.id", ondelete="CASCADE"), index=True)
    severity: Mapped[str] = mapped_column(String(20))
    message: Mapped[str] = mapped_column(Text)
    stockout_date: Mapped[dt.date] = mapped_column(Date)
    reorder_by: Mapped[dt.date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), server_default=AlertStatus.open.value)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())