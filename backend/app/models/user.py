from datetime import datetime

from sqlalchemy import Boolean, Integer, String, DateTime, false, func, true
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    is_platform_admin: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @validates("email")
    def normalize_email(self, key: str, value: str) -> str:
        return value.strip().lower()