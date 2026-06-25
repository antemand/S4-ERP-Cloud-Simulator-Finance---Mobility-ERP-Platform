"""Payment schemas."""
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class PaymentAllocationCreate(BaseModel):
    invoice_id: int
    allocated_amount: Decimal


class PaymentCreate(BaseModel):
    customer_id: int
    payment_date: date
    value_date: Optional[date] = None
    amount: Decimal
    currency: str = "EUR"
    payment_method: str = "BANK_TRANSFER"
    reference: Optional[str] = None
    bank_account: Optional[str] = None
    allocations: List[PaymentAllocationCreate] = []


class PaymentAllocationOut(BaseModel):
    id: int
    payment_id: int
    invoice_id: int
    allocated_amount: Decimal
    allocation_date: date
    clearing_document: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class PaymentOut(BaseModel):
    id: int
    payment_number: str
    customer_id: int
    payment_date: date
    value_date: Optional[date]
    amount: Decimal
    currency: str
    payment_method: str
    reference: Optional[str]
    bank_account: Optional[str]
    status: str
    created_at: datetime
    allocations: List[PaymentAllocationOut] = []

    model_config = ConfigDict(from_attributes=True)
