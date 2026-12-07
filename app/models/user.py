"""Users tablosu (skills/backend-mssql.md)."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, String, Unicode, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UserRole(StrEnum):
    ADMIN = "ADMIN"
    ENGINEER = "ENGINEER"
    EXECUTIVE = "EXECUTIVE"


class User(Base):
    __tablename__ = "Users"

    user_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(Unicode(100))  # NVARCHAR: Türkçe karakterler için
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
