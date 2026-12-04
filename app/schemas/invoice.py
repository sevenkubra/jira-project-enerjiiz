from datetime import datetime
from decimal import Decimal
import re
from pydantic import BaseModel, ConfigDict, Field, field_validator


class InvoiceCreate(BaseModel):
    meter_id: int = Field(..., gt=0, description="Faturanın ait olduğu sayaç ID")
    billing_period: str = Field(..., min_length=7, max_length=7, description="Fatura dönemi (YYYY-MM)")
    consumption_amount: Decimal = Field(..., ge=Decimal("0"), description="Tüketim miktarı (>= 0)")
    total_cost_tl: Decimal = Field(..., ge=Decimal("0"), description="Vergiler dahil toplam tutar TL (>= 0)")

    @field_validator("billing_period")
    @classmethod
    def validate_billing_period(cls, v: str) -> str:
        value = v.strip()
        if not re.fullmatch(r"(?:19|20)\d{2}-(0[1-9]|1[0-2])", value):
            raise ValueError("billing_period 'YYYY-MM' biçiminde ve ay değeri 01-12 aralığında olmalıdır.")
        return value


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    invoice_id: int
    meter_id: int
    billing_period: str
    consumption_amount: Decimal
    total_cost_tl: Decimal
    entry_method: str
    uploaded_by: int
    created_at: datetime
