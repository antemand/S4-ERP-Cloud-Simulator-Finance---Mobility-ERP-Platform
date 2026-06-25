"""Customer schemas."""
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, ConfigDict


class CustomerBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    legal_form: Optional[str] = "GmbH"
    tax_number: Optional[str] = None
    vat_id: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    country: str = "DE"
    industry: Optional[str] = None
    credit_limit: Decimal = 0
    payment_terms: str = "NET30"
    customer_segment: str = "STANDARD"


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    legal_form: Optional[str] = None
    tax_number: Optional[str] = None
    vat_id: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    industry: Optional[str] = None
    credit_limit: Optional[Decimal] = None
    payment_terms: Optional[str] = None
    customer_segment: Optional[str] = None
    status: Optional[str] = None


class CustomerOut(CustomerBase):
    id: int
    customer_number: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
