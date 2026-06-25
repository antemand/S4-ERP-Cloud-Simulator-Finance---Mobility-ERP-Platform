"""Subscription + BillingCycle schemas."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


class SubscriptionBase(BaseModel):
    customer_id: int
    vehicle_id: Optional[int] = None
    plan_type: str = "ALL_INCLUSIVE"
    monthly_rate: Decimal
    included_km_per_month: int = 1500
    extra_km_rate: Decimal = Decimal("0.25")
    start_date: date
    end_date: date
    term_months: int = 12
    notice_period_days: int = 30
    auto_renew: str = "NO"
    notes: Optional[str] = None

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v: date, info):
        s = info.data.get("start_date")
        if s and v <= s:
            raise ValueError("end_date must be after start_date")
        return v


class SubscriptionCreate(SubscriptionBase):
    pass


class SubscriptionUpdate(BaseModel):
    vehicle_id: Optional[int] = None
    monthly_rate: Optional[Decimal] = None
    end_date: Optional[date] = None
    status: Optional[str] = None
    auto_renew: Optional[str] = None
    notes: Optional[str] = None


class BillingCycleOut(BaseModel):
    id: int
    subscription_id: int
    cycle_number: int
    period_start: date
    period_end: date
    base_amount: Decimal
    usage_amount: Decimal
    total_amount: Decimal
    km_driven: int
    invoice_id: Optional[int]
    status: str

    model_config = ConfigDict(from_attributes=True)


class SubscriptionOut(SubscriptionBase):
    id: int
    subscription_number: str
    status: str
    created_at: datetime
    updated_at: datetime
    billing_cycles: list[BillingCycleOut] = []

    model_config = ConfigDict(from_attributes=True)
