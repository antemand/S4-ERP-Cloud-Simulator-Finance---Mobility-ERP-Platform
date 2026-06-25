"""Usage event - mobility telemetry (km driven, etc.)."""
from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, String

from app.core.database import Base
from app.models._base import TimestampMixin


class UsageEvent(Base, TimestampMixin):
    __tablename__ = "usage_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True, index=True)
    event_date = Column(Date, nullable=False, index=True)
    event_type = Column(String(20), default="MILEAGE", nullable=False)
    # MILEAGE | FUEL | CHARGING | MAINTENANCE | DAMAGE
    km = Column(Integer, default=0, nullable=False)
    energy_kwh = Column(Numeric(10, 2), default=0, nullable=False)
    fuel_liters = Column(Numeric(10, 2), default=0, nullable=False)
    cost_amount = Column(Numeric(18, 2), default=0, nullable=False)
    notes = Column(String(500), nullable=True)
