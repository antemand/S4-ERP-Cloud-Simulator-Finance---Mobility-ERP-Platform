"""GL Entry schemas."""
from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict


class GLEntryOut(BaseModel):
    id: int
    document_number: str
    line_number: int
    posting_date: date
    document_date: date
    fiscal_year: int
    fiscal_period: int
    gl_account: str
    cost_center_id: Optional[int]
    customer_id: Optional[int]
    debit_amount: Decimal
    credit_amount: Decimal
    currency: str
    amount_in_local_currency: Decimal
    reference_document_type: Optional[str]
    reference_document_id: Optional[int]
    text: Optional[str]
    document_type: str
    company_code: str

    model_config = ConfigDict(from_attributes=True)
