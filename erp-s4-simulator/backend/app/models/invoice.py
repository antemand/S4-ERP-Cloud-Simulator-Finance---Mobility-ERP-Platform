"""Invoice header + items - SAP VBRK / VBRP simulation (billing document)."""
from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models._base import TimestampMixin


class Invoice(Base, TimestampMixin):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_number = Column(String(30), unique=True, nullable=False, index=True)  # Billing doc
    invoice_type = Column(String(10), default="F2", nullable=False)  # F2 invoice, RE credit memo
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    cost_center_id = Column(Integer, ForeignKey("cost_centers.id"), nullable=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True, index=True)

    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    posting_date = Column(Date, nullable=False)

    # Amounts
    net_amount = Column(Numeric(18, 2), default=0, nullable=False)
    tax_amount = Column(Numeric(18, 2), default=0, nullable=False)
    gross_amount = Column(Numeric(18, 2), default=0, nullable=False)
    paid_amount = Column(Numeric(18, 2), default=0, nullable=False)
    outstanding_amount = Column(Numeric(18, 2), default=0, nullable=False)
    currency = Column(String(3), default="EUR", nullable=False)

    # Status workflow
    status = Column(
        String(20),
        default="DRAFT",
        nullable=False,
        index=True,
    )  # DRAFT | POSTED | PARTIALLY_PAID | PAID | OVERDUE | CANCELLED
    payment_status = Column(String(20), default="OPEN", nullable=False)  # OPEN | PARTIAL | CLEARED

    reference = Column(String(120), nullable=True)
    notes = Column(String(500), nullable=True)

    customer = relationship("Customer", back_populates="invoices")
    items = relationship(
        "InvoiceItem",
        back_populates="invoice",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    payments = relationship("PaymentAllocation", back_populates="invoice")


class InvoiceItem(Base, TimestampMixin):
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    line_number = Column(Integer, nullable=False)
    material_number = Column(String(40), nullable=True)
    description = Column(String(255), nullable=False)
    quantity = Column(Numeric(18, 3), default=1, nullable=False)
    unit = Column(String(10), default="EA", nullable=False)
    unit_price = Column(Numeric(18, 2), default=0, nullable=False)
    net_amount = Column(Numeric(18, 2), default=0, nullable=False)
    tax_rate = Column(Numeric(5, 2), default=19.00, nullable=False)
    tax_amount = Column(Numeric(18, 2), default=0, nullable=False)
    gl_account = Column(String(20), default="800000", nullable=False)  # Revenue account
    cost_center_id = Column(Integer, ForeignKey("cost_centers.id"), nullable=True)

    invoice = relationship("Invoice", back_populates="items")
