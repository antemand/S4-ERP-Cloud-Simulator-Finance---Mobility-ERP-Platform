"""Cost Center schemas."""
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class CostCenterBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    responsible_person: Optional[str] = None
    department: Optional[str] = None
    company_code: str = "1000"
    currency: str = "EUR"
    annual_budget: Decimal = 0
    parent_cost_center: Optional[str] = None
    hierarchy_level: int = 1
    controlling_area: str = "0001"


class CostCenterCreate(CostCenterBase):
    pass


class CostCenterUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    responsible_person: Optional[str] = None
    department: Optional[str] = None
    annual_budget: Optional[Decimal] = None
    consumed_budget: Optional[Decimal] = None
    status: Optional[str] = None


class CostCenterOut(CostCenterBase):
    id: int
    cost_center_code: str
    consumed_budget: Decimal
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
