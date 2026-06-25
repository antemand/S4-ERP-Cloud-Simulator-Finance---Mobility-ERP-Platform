"""Invoice schemas."""
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


class InvoiceItemCreate(BaseModel):
    line_number: int
    material_number: Optional[str] = None
    description: str
    quantity: Decimal = 1
    unit: str = "EA"
    unit_price: Decimal
    tax_rate: Decimal = Decimal("19.00")
    gl_account: str = "800000"
    cost_center_id: Optional[int] = None


class InvoiceItemOut(InvoiceItemCreate):
    id: int
    net_amount: Decimal
    tax_amount: Decimal

    model_config = ConfigDict(from_attributes=True)


class InvoiceCreate(BaseModel):
    customer_id: int
    cost_center_id: Optional[int] = None
    subscription_id: Optional[int] = None
    invoice_type: str = "F2"
    invoice_date: date
    due_date: date
    posting_date: date
    currency: str = "EUR"
    reference: Optional[str] = None
    notes: Optional[str] = None
    items: List[InvoiceItemCreate] = Field(min_length=1)

    @field_validator("due_date")
    @classmethod
    def due_after_invoice(cls, v: date, info):
        inv = info.data.get("invoice_date")
        if inv and v < inv:
            raise ValueError("due_date must be >= invoice_date")
        return v


class InvoiceUpdate(BaseModel):
    notes: Optional[str] = None
    reference: Optional[str] = None
    cost_center_id: Optional[int] = None
    status: Optional[str] = None


class InvoiceOut(BaseModel):
    id: int
    invoice_number: str
    invoice_type: str
    customer_id: int
    cost_center_id: Optional[int]
    subscription_id: Optional[int]
    invoice_date: date
    due_date: date
    posting_date: date
    net_amount: Decimal
    tax_amount: Decimal
    gross_amount: Decimal
    paid_amount: Decimal
    outstanding_amount: Decimal
    currency: str
    status: str
    payment_status: str
    reference: Optional[str]
    notes: Optional[str]
    created_at: datetime
    items: List[InvoiceItemOut] = []

    model_config = ConfigDict(from_attributes=True)
