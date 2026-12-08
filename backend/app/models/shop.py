from datetime import datetime

from sqlalchemy import Integer, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

class Shop(Base):
    __tablename__ = "shops"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    name : Mapped[str] = mapped_column(String(100))
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())