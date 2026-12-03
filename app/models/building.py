from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.meter import Meter
import enum
from decimal import Decimal
from sqlalchemy import CheckConstraint, Integer, Numeric, String
from sqlalchemy.dialects.mssql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class BuildingType(str, enum.Enum):
    EGITIM = "EGITIM"
    KUTUPHANE = "KUTUPHANE"
    YEMEKHANE = "YEMEKHANE"
    IDARI = "IDARI"


class Building(Base):
    __tablename__ = "Buildings"
    __table_args__ = (
        CheckConstraint(
            "building_type IN (N'EGITIM', N'KUTUPHANE', N'YEMEKHANE', N'IDARI')",
            name="CK_Buildings_building_type",
        ),
        CheckConstraint("area_sqm > 0", name="CK_Buildings_area_sqm"),
        CheckConstraint("occupant_count >= 0", name="CK_Buildings_occupant_count"),
        CheckConstraint(
            "efficiency_score IS NULL OR (efficiency_score BETWEEN 1 AND 100)",
            name="CK_Buildings_efficiency_score",
        ),
    )

    building_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    building_name: Mapped[str] = mapped_column(String(150), nullable=False)
    building_type: Mapped[str] = mapped_column(String(20), nullable=False)
    area_sqm: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    occupant_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    efficiency_score: Mapped[int | None] = mapped_column(TINYINT, nullable=True)

    meters: Mapped[list["Meter"]] = relationship(
        "Meter", back_populates="building", cascade="all, delete-orphan"
    )
