import enum
from datetime import datetime
from decimal import Decimal
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class EntryMethod(str, enum.Enum):
    EXCEL = "EXCEL"
    FORM = "FORM"


class Invoice(Base):
    __tablename__ = "Invoices"
    __table_args__ = (
        UniqueConstraint("meter_id", "billing_period", name="UQ_Invoices_meter_period"),
        CheckConstraint("consumption_amount >= 0", name="CK_Invoices_consumption_amount"),
        CheckConstraint("total_cost_tl >= 0", name="CK_Invoices_total_cost_tl"),
        CheckConstraint(
            "entry_method IN (N'EXCEL', N'FORM')",
            name="CK_Invoices_entry_method",
        ),
    )

    invoice_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meter_id: Mapped[int] = mapped_column(Integer, ForeignKey("Meters.meter_id"), nullable=False)
    billing_period: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    consumption_amount: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    total_cost_tl: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    entry_method: Mapped[str] = mapped_column(String(10), nullable=False, default=EntryMethod.EXCEL.value)
    uploaded_by: Mapped[int] = mapped_column(Integer, ForeignKey("Users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.sysdatetime())

    meter: Mapped["Meter"] = relationship("Meter", back_populates="invoices")
