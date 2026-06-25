"""
InvoiceService (ZCL_INVOICE_SVC) - the reference service.
SAP VBRK / VBRP billing document simulation.

Business rules:
  - Net amount = sum(items)
  - Tax amount = net * tax_rate
  - Gross amount = net + tax
  - Outstanding amount = gross - paid
  - Auto status transitions: DRAFT -> POSTED -> (PARTIALLY_PAID | PAID | OVERDUE)
  - On POST: triggers GL posting + domain event
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.core.events import EventTypes
from app.models.customer import Customer
from app.models.invoice import Invoice, InvoiceItem
from app.schemas.invoice import InvoiceCreate, InvoiceUpdate
from app.services.base import BaseService

logger = logging.getLogger("erp.service.invoice")


class InvoiceService(BaseService):
    def __init__(self, db: Session, actor: str = "system"):
        super().__init__(actor=actor)
        self.db = db

    # ---------- READ ----------
    def get_by_id(self, invoice_id: int, with_items: bool = True) -> Optional[Invoice]:
        q = self.db.query(Invoice).filter(Invoice.id == invoice_id)
        if with_items:
            q = q.options(selectinload(Invoice.items))
        return q.first()

    def get_by_number(self, number: str) -> Optional[Invoice]:
        return (
            self.db.query(Invoice)
            .options(selectinload(Invoice.items))
            .filter(Invoice.invoice_number == number)
            .first()
        )

    def list(
        self,
        search: Optional[str] = None,
        status: Optional[str] = None,
        customer_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Invoice]:
        q = self.db.query(Invoice).options(selectinload(Invoice.items))
        if search:
            like = f"%{search}%"
            q = q.filter(or_(Invoice.invoice_number.ilike(like), Invoice.notes.ilike(like)))
        if status:
            q = q.filter(Invoice.status == status)
        if customer_id:
            q = q.filter(Invoice.customer_id == customer_id)
        return q.order_by(Invoice.invoice_date.desc()).offset(skip).limit(limit).all()

    def count(self, status: Optional[str] = None) -> int:
        q = self.db.query(Invoice)
        if status:
            q = q.filter(Invoice.status == status)
        return q.count()

    def outstanding_invoices(self) -> List[Invoice]:
        return (
            self.db.query(Invoice)
            .options(selectinload(Invoice.items))
            .filter(Invoice.outstanding_amount > 0)
            .filter(Invoice.status.in_(["POSTED", "PARTIALLY_PAID", "OVERDUE"]))
            .all()
        )

    def overdue_invoices(self, as_of: Optional[date] = None) -> List[Invoice]:
        ref = as_of or date.today()
        return (
            self.db.query(Invoice)
            .options(selectinload(Invoice.items))
            .filter(Invoice.outstanding_amount > 0)
            .filter(Invoice.due_date < ref)
            .all()
        )

    # ---------- CREATE ----------
    def create(self, payload: InvoiceCreate) -> Invoice:
        customer = self.db.query(Customer).filter(Customer.id == payload.customer_id).first()
        if not customer:
            raise ValueError(f"Customer {payload.customer_id} not found")
        if customer.status != "ACTIVE":
            raise ValueError(f"Customer {customer.customer_number} is {customer.status} - cannot bill")

        # Build header
        inv = Invoice(
            invoice_number=self.next_document_number("VBRK", "RV"),
            created_by=self.actor,
            changed_by=self.actor,
            status="DRAFT",
            payment_status="OPEN",
            **payload.model_dump(exclude={"items"}),
        )
        # Compute totals from items
        net = Decimal("0.00")
        tax = Decimal("0.00")
        items: List[InvoiceItem] = []
        for it in payload.items:
            line_net = (it.quantity * it.unit_price).quantize(Decimal("0.01"))
            line_tax = (line_net * it.tax_rate / Decimal("100")).quantize(Decimal("0.01"))
            net += line_net
            tax += line_tax
            items.append(
                InvoiceItem(
                    **it.model_dump(),
                    net_amount=line_net,
                    tax_amount=line_tax,
                )
            )
        inv.items = items
        inv.net_amount = net
        inv.tax_amount = tax
        inv.gross_amount = (net + tax).quantize(Decimal("0.01"))
        inv.outstanding_amount = inv.gross_amount

        self.db.add(inv)
        self.db.flush()
        self.write_audit_log(
            self.db,
            event_type="INVOICE_CREATED",
            action="CREATE",
            aggregate_type="Invoice",
            aggregate_id=inv.invoice_number,
            description=f"Invoice {inv.invoice_number} created, gross={inv.gross_amount}",
        )
        self.db.commit()
        self.db.refresh(inv)

        self.emit(
            EventTypes.INVOICE_CREATED,
            aggregate_type="Invoice",
            aggregate_id=inv.id,
            payload={
                "invoice_number": inv.invoice_number,
                "customer_id": inv.customer_id,
                "gross_amount": float(inv.gross_amount),
                "currency": inv.currency,
            },
        )
        return inv

    # ---------- POST (DRAFT -> POSTED) ----------
    def post(self, invoice_id: int) -> Invoice:
        inv = self.get_by_id(invoice_id)
        if not inv:
            raise ValueError(f"Invoice {invoice_id} not found")
        if inv.status != "DRAFT":
            raise ValueError(f"Invoice {inv.invoice_number} is {inv.status}, cannot POST")

        inv.status = "POSTED"
        inv.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="INVOICE_POSTED",
            action="POST",
            aggregate_type="Invoice",
            aggregate_id=inv.invoice_number,
        )
        self.db.commit()
        self.db.refresh(inv)

        # GL posting is handled by listener (decoupled)
        self.emit(
            EventTypes.INVOICE_POSTED,
            aggregate_type="Invoice",
            aggregate_id=inv.id,
            payload={
                "invoice_number": inv.invoice_number,
                "customer_id": inv.customer_id,
                "net_amount": float(inv.net_amount),
                "tax_amount": float(inv.tax_amount),
                "gross_amount": float(inv.gross_amount),
                "cost_center_id": inv.cost_center_id,
                "subscription_id": inv.subscription_id,
                "posting_date": inv.posting_date.isoformat(),
            },
        )
        return inv

    # ---------- UPDATE ----------
    def update(self, invoice_id: int, payload: InvoiceUpdate) -> Invoice:
        inv = self.get_by_id(invoice_id)
        if not inv:
            raise ValueError(f"Invoice {invoice_id} not found")
        if inv.status in ["PAID", "CANCELLED"]:
            raise ValueError(f"Invoice {inv.status} - cannot modify")
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(inv, k, v)
        inv.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="INVOICE_UPDATED",
            action="UPDATE",
            aggregate_type="Invoice",
            aggregate_id=inv.invoice_number,
        )
        self.db.commit()
        self.db.refresh(inv)
        return inv

    # ---------- CANCEL ----------
    def cancel(self, invoice_id: int, reason: str = "") -> Invoice:
        inv = self.get_by_id(invoice_id)
        if not inv:
            raise ValueError(f"Invoice {invoice_id} not found")
        if inv.paid_amount and inv.paid_amount > 0:
            raise ValueError("Cannot cancel an invoice with payments")
        inv.status = "CANCELLED"
        inv.outstanding_amount = 0
        inv.changed_by = self.actor
        inv.notes = (inv.notes or "") + f" | CANCELLED: {reason}"
        self.write_audit_log(
            self.db,
            event_type="INVOICE_CANCELLED",
            action="CANCEL",
            aggregate_type="Invoice",
            aggregate_id=inv.invoice_number,
        )
        self.db.commit()
        self.db.refresh(inv)
        return inv

    # ---------- AGED REPORT (FI-AR aging buckets) ----------
    def aged_outstanding_report(self) -> dict:
        today = date.today()
        buckets = {"0-30": 0.0, "31-60": 0.0, "61-90": 0.0, "91+": 0.0}
        total = 0.0
        for inv in self.outstanding_invoices():
            days = (today - inv.due_date).days
            amount = float(inv.outstanding_amount)
            total += amount
            if days <= 30:
                buckets["0-30"] += amount
            elif days <= 60:
                buckets["31-60"] += amount
            elif days <= 90:
                buckets["61-90"] += amount
            else:
                buckets["91+"] += amount
        return {"total_outstanding": round(total, 2), "buckets": {k: round(v, 2) for k, v in buckets.items()}}

    # ---------- Status refresh job (called by scheduler) ----------
    def refresh_overdue_status(self) -> int:
        today = date.today()
        count = 0
        for inv in self.outstanding_invoices():
            if inv.due_date < today and inv.status in ["POSTED", "PARTIALLY_PAID"]:
                inv.status = "OVERDUE"
                inv.changed_by = "system"
                self.db.flush()
                count += 1
        if count:
            self.db.commit()
        return count
