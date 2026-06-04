"""Customer master data - SAP KNA1 / BP (Business Partner) simulation."""
from sqlalchemy import Column, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models._base import TimestampMixin


class Customer(Base, TimestampMixin):
    """Business Partner / Customer master."""
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_number = Column(String(20), unique=True, nullable=False, index=True)  # BP role
    name = Column(String(255), nullable=False)
    legal_form = Column(String(50), nullable=True)  # GmbH, AG, UG, Person
    tax_number = Column(String(50), nullable=True)
    vat_id = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)

    address_line1 = Column(String(255), nullable=True)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(120), nullable=True)
    postal_code = Column(String(20), nullable=True)
    country = Column(String(3), nullable=True, default="DE")  # ISO-3166-1 alpha-3

    industry = Column(String(80), nullable=True)
    credit_limit = Column(Numeric(18, 2), default=0, nullable=False)
    payment_terms = Column(String(40), default="NET30", nullable=False)  # NET14, NET30, NET60
    customer_segment = Column(String(40), default="STANDARD", nullable=False)  # VIP, STANDARD, FLEET

    status = Column(String(20), default="ACTIVE", nullable=False)  # ACTIVE | BLOCKED | INACTIVE

    invoices = relationship("Invoice", back_populates="customer", lazy="dynamic")
    payments = relationship("Payment", back_populates="customer", lazy="dynamic")
    subscriptions = relationship("Subscription", back_populates="customer", lazy="dynamic")
