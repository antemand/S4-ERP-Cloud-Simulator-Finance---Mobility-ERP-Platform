"""Vehicle master - mobility asset similar to SAP EQUI/vehicle master."""
from sqlalchemy import Column, Date, Integer, Numeric, String

from app.core.database import Base
from app.models._base import TimestampMixin


class Vehicle(Base, TimestampMixin):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    vin = Column(String(40), unique=True, nullable=False, index=True)
    license_plate = Column(String(20), unique=True, nullable=False, index=True)
    make = Column(String(80), nullable=False)
    model = Column(String(80), nullable=False)
    model_year = Column(Integer, nullable=False)
    segment = Column(String(40), default="MID_SIZE", nullable=False)
    # COMPACT | MID_SIZE | SUV | LUXURY | ELECTRIC | VAN
    color = Column(String(40), nullable=True)
    fuel_type = Column(String(20), default="GASOLINE", nullable=False)
    # GASOLINE | DIESEL | ELECTRIC | HYBRID
    transmission = Column(String(20), default="AUTOMATIC", nullable=False)

    acquisition_date = Column(Date, nullable=True)
    acquisition_cost = Column(Numeric(18, 2), default=0, nullable=False)
    monthly_depreciation = Column(Numeric(18, 2), default=0, nullable=False)
    current_value = Column(Numeric(18, 2), default=0, nullable=False)
    odometer_km = Column(Integer, default=0, nullable=False)

    # Mobility status
    status = Column(String(20), default="AVAILABLE", nullable=False, index=True)
    # AVAILABLE | ASSIGNED | MAINTENANCE | RETIRED
    home_location = Column(String(120), nullable=True)
    notes = Column(String(500), nullable=True)
