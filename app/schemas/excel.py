from decimal import Decimal
from pydantic import BaseModel, Field


class ExcelRowError(BaseModel):
    row: int
    reason: str


class ExcelUploadSummary(BaseModel):
    total_rows: int = Field(..., ge=0)
    inserted_count: int = Field(..., ge=0)
    skipped_count: int = Field(..., ge=0)
    errors: list[ExcelRowError] = Field(default_factory=list)


class ExcelParsedInvoiceRow(BaseModel):
    subscriber_no: str
    resource_type: str
    billing_period: str
    consumption_amount: Decimal
    total_cost_tl: Decimal
