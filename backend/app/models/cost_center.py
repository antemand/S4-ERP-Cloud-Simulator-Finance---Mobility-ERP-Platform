"""Cost Center master - SAP KOSTL / CSKS simulation."""
from sqlalchemy import Column, Integer, Numeric, String

from app.core.database import Base
from app.models._base import TimestampMixin


class CostCenter(Base, TimestampMixin):
    __tablename__ = "cost_centers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    cost_center_code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    responsible_person = Column(String(255), nullable=True)
    department = Column(String(120), nullable=True)
    company_code = Column(String(10), default="1000", nullable=False)
    currency = Column(String(3), default="EUR", nullable=False)

    # Budget tracking
    annual_budget = Column(Numeric(18, 2), default=0, nullable=False)
    consumed_budget = Column(Numeric(18, 2), default=0, nullable=False)

    # Hierarchy
    parent_cost_center = Column(String(20), nullable=True)
    hierarchy_level = Column(Integer, default=1, nullable=False)

    # Controlling area
    controlling_area = Column(String(10), default="0001", nullable=False)

    status = Column(String(20), default="ACTIVE", nullable=False)  # ACTIVE | INACTIVE | LOCKED
