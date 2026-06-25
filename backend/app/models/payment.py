"""Payments + allocations - SAP BSEG / BSID simulation (customer invoice clearing)."""
from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models._base import TimestampMixin


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    payment_number = Column(String(30), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    payment_date = Column(Date, nullable=False)
    value_date = Column(Date, nullable=True)
    amount = Column(Numeric(18, 2), nullable=False)
    currency = Column(String(3), default="EUR", nullable=False)
    payment_method = Column(String(20), default="BANK_TRANSFER", nullable=False)
    # BANK_TRANSFER | SEPA | CARD | CASH | DIRECT_DEBIT
    reference = Column(String(120), nullable=True)
    bank_account = Column(String(40), nullable=True)
    status = Column(String(20), default="RECEIVED", nullable=False, index=True)
    # RECEIVED | MATCHED | PARTIALLY_MATCHED | UNMATCHED | REVERSED

    customer = relationship("Customer", back_populates="payments")
    allocations = relationship(
        "PaymentAllocation", back_populates="payment", cascade="all, delete-orphan"
    )


class PaymentAllocation(Base, TimestampMixin):
    """Clearing record: how much of a payment clears which invoice."""
    __tablename__ = "payment_allocations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    payment_id = Column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    allocated_amount = Column(Numeric(18, 2), nullable=False)
    allocation_date = Column(Date, nullable=False)
    clearing_document = Column(String(30), nullable=True)  # SAP AUGBL

    payment = relationship("Payment", back_populates="allocations")
    invoice = relationship("Invoice", back_populates="payments")
