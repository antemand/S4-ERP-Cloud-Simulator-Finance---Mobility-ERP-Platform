"""Vehicle schemas."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class VehicleBase(BaseModel):
    vin: str = Field(min_length=5, max_length=40)
    license_plate: str = Field(min_length=1, max_length=20)
    make: str
    model: str
    model_year: int = Field(ge=1990, le=2030)
    segment: str = "MID_SIZE"
    color: Optional[str] = None
    fuel_type: str = "GASOLINE"
    transmission: str = "AUTOMATIC"
    acquisition_date: Optional[date] = None
    acquisition_cost: Decimal = 0
    monthly_depreciation: Decimal = 0
    current_value: Decimal = 0
    odometer_km: int = 0
    status: str = "AVAILABLE"
    home_location: Optional[str] = None
    notes: Optional[str] = None


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    status: Optional[str] = None
    current_value: Optional[Decimal] = None
    odometer_km: Optional[int] = None
    home_location: Optional[str] = None
    notes: Optional[str] = None


class VehicleOut(VehicleBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
