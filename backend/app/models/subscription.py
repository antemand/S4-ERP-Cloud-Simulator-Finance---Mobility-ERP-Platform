"""Subscription + Billing Cycle - FINN-inspired vehicle leasing subscription."""
from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models._base import TimestampMixin


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subscription_number = Column(String(30), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True, index=True)

    plan_type = Column(String(30), default="ALL_INCLUSIVE", nullable=False)
    # ALL_INCLUSIVE | FLEX | BUSINESS | SHORT_TERM
    monthly_rate = Column(Numeric(18, 2), nullable=False)
    included_km_per_month = Column(Integer, default=1500, nullable=False)
    extra_km_rate = Column(Numeric(18, 4), default=0.25, nullable=False)

    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    term_months = Column(Integer, nullable=False, default=12)
    notice_period_days = Column(Integer, default=30, nullable=False)

    status = Column(
        String(20),
        default="CREATED",
        nullable=False,
        index=True,
    )  # CREATED | ACTIVE | PAUSED | TERMINATED | EXPIRED

    auto_renew = Column(String(3), default="NO", nullable=False)
    notes = Column(String(500), nullable=True)

    customer = relationship("Customer", back_populates="subscriptions")
    vehicle = relationship("Vehicle")
    billing_cycles = relationship(
        "BillingCycle",
        back_populates="subscription",
        cascade="all, delete-orphan",
    )


class BillingCycle(Base, TimestampMixin):
    """One billing period within a subscription (monthly)."""
    __tablename__ = "billing_cycles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subscription_id = Column(
        Integer, ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    cycle_number = Column(Integer, nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)

    base_amount = Column(Numeric(18, 2), default=0, nullable=False)
    usage_amount = Column(Numeric(18, 2), default=0, nullable=False)  # over-km charges
    total_amount = Column(Numeric(18, 2), default=0, nullable=False)
    km_driven = Column(Integer, default=0, nullable=False)

    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True, index=True)
    status = Column(String(20), default="PLANNED", nullable=False)
    # PLANNED | INVOICED | CLOSED

    subscription = relationship("Subscription", back_populates="billing_cycles")
