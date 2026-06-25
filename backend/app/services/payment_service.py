"""
PaymentService (ZCL_PAYMENT_SVC) - payment receipt + invoice clearing.
SAP F-28 (incoming payment) + FB05 (clear) simulation.

Business rules:
  - A payment can be allocated to one or many invoices
  - Allocations must not exceed either payment or invoice outstanding amount
  - Invoice status auto-updates: OPEN -> PARTIAL -> CLEARED
  - On RECEIVED: triggers GL posting (debit bank / credit customer)
  - On MATCHED: triggers reconciliation event
"""
from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from typing import List, Optional

from sqlalchemy.orm import Session, selectinload

from app.core.events import EventTypes
from app.models.customer import Customer
from app.models.invoice import Invoice
from app.models.payment import Payment, PaymentAllocation
from app.schemas.payment import PaymentCreate
from app.services.base import BaseService

logger = logging.getLogger("erp.service.payment")


class PaymentService(BaseService):
    def __init__(self, db: Session, actor: str = "system"):
        super().__init__(actor=actor)
        self.db = db

    # ---------- READ ----------
    def get_by_id(self, payment_id: int) -> Optional[Payment]:
        return (
            self.db.query(Payment)
            .options(selectinload(Payment.allocations))
            .filter(Payment.id == payment_id)
            .first()
        )

    def get_by_number(self, number: str) -> Optional[Payment]:
        return (
            self.db.query(Payment)
            .options(selectinload(Payment.allocations))
            .filter(Payment.payment_number == number)
            .first()
        )

    def list(
        self,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Payment]:
        q = self.db.query(Payment).options(selectinload(Payment.allocations))
        if customer_id:
            q = q.filter(Payment.customer_id == customer_id)
        if status:
            q = q.filter(Payment.status == status)
        return q.order_by(Payment.payment_date.desc()).offset(skip).limit(limit).all()

    def count(self, status: Optional[str] = None) -> int:
        q = self.db.query(Payment)
        if status:
            q = q.filter(Payment.status == status)
        return q.count()

    # ---------- CREATE + ALLOCATE ----------
    def create(self, payload: PaymentCreate) -> Payment:
        customer = self.db.query(Customer).filter(Customer.id == payload.customer_id).first()
        if not customer:
            raise ValueError(f"Customer {payload.customer_id} not found")

        # Sum allocations
        total_alloc = sum(
            (a.allocated_amount for a in payload.allocations), Decimal("0.00")
        )
        if total_alloc > payload.amount:
            raise ValueError(
                f"Allocations ({total_alloc}) exceed payment amount ({payload.amount})"
            )

        payment = Payment(
            payment_number=self.next_document_number("BELNR", "PAY"),
            created_by=self.actor,
            changed_by=self.actor,
            status="RECEIVED",
            **payload.model_dump(exclude={"allocations"}),
        )
        self.db.add(payment)
        self.db.flush()
        self.write_audit_log(
            self.db,
            event_type="PAYMENT_RECEIVED",
            action="CREATE",
            aggregate_type="Payment",
            aggregate_id=payment.payment_number,
            description=f"Payment received amount={payment.amount}",
        )

        # Apply allocations
        for alloc in payload.allocations:
            inv = self.db.query(Invoice).filter(Invoice.id == alloc.invoice_id).first()
            if not inv:
                raise ValueError(f"Invoice {alloc.invoice_id} not found")
            if inv.customer_id != payment.customer_id:
                raise ValueError(
                    f"Invoice {inv.invoice_number} does not belong to customer {customer.customer_number}"
                )
            if alloc.allocated_amount > inv.outstanding_amount:
                raise ValueError(
                    f"Allocation {alloc.allocated_amount} exceeds invoice outstanding {inv.outstanding_amount}"
                )

            pa = PaymentAllocation(
                payment_id=payment.id,
                invoice_id=inv.id,
                allocated_amount=alloc.allocated_amount,
                allocation_date=date.today(),
                clearing_document=payment.payment_number,
            )
            self.db.add(pa)

            # Update invoice amounts
            inv.paid_amount = (inv.paid_amount or Decimal("0")) + alloc.allocated_amount
            inv.outstanding_amount = inv.gross_amount - inv.paid_amount
            if inv.outstanding_amount <= 0:
                inv.outstanding_amount = Decimal("0")
                inv.status = "PAID"
                inv.payment_status = "CLEARED"
            else:
                inv.status = "PARTIALLY_PAID"
                inv.payment_status = "PARTIAL"
            inv.changed_by = self.actor

        # Payment status
        if total_alloc == payment.amount:
            payment.status = "MATCHED"
        elif total_alloc > 0:
            payment.status = "PARTIALLY_MATCHED"
        else:
            payment.status = "UNMATCHED"

        self.db.commit()
        self.db.refresh(payment)

        # Events
        self.emit(
            EventTypes.PAYMENT_RECEIVED,
            aggregate_type="Payment",
            aggregate_id=payment.id,
            payload={
                "payment_number": payment.payment_number,
                "customer_id": payment.customer_id,
                "amount": float(payment.amount),
                "allocated": float(total_alloc),
                "currency": payment.currency,
                "payment_date": payment.payment_date.isoformat(),
            },
        )
        if total_alloc > 0:
            self.emit(
                EventTypes.PAYMENT_MATCHED,
                aggregate_type="Payment",
                aggregate_id=payment.id,
                payload={
                    "payment_number": payment.payment_number,
                    "allocations": [
                        {"invoice_id": a.invoice_id, "amount": float(a.allocated_amount)}
                        for a in payment.allocations
                    ],
                },
            )
        return payment

    # ---------- MATCH ORPHAN PAYMENT (allocate later) ----------
    def match_payment(self, payment_id: int, allocations: List[dict]) -> Payment:
        payment = self.get_by_id(payment_id)
        if not payment:
            raise ValueError(f"Payment {payment_id} not found")
        if payment.status == "MATCHED":
            raise ValueError("Payment already fully matched")

        already_alloc = sum(
            (a.allocated_amount for a in payment.allocations), Decimal("0.00")
        )
        remaining = payment.amount - already_alloc

        for alloc in allocations:
            amt = Decimal(str(alloc["allocated_amount"]))
            if amt > remaining:
                raise ValueError(f"Allocation {amt} exceeds remaining {remaining}")
            inv = self.db.query(Invoice).filter(Invoice.id == alloc["invoice_id"]).first()
            if not inv:
                raise ValueError(f"Invoice {alloc['invoice_id']} not found")
            pa = PaymentAllocation(
                payment_id=payment.id,
                invoice_id=inv.id,
                allocated_amount=amt,
                allocation_date=date.today(),
                clearing_document=payment.payment_number,
            )
            self.db.add(pa)

            inv.paid_amount = (inv.paid_amount or Decimal("0")) + amt
            inv.outstanding_amount = inv.gross_amount - inv.paid_amount
            if inv.outstanding_amount <= 0:
                inv.outstanding_amount = Decimal("0")
                inv.status = "PAID"
                inv.payment_status = "CLEARED"
            else:
                inv.status = "PARTIALLY_PAID"
                inv.payment_status = "PARTIAL"
            inv.changed_by = self.actor
            remaining -= amt

        new_alloc = already_alloc + sum(
            (Decimal(str(a["allocated_amount"])) for a in allocations), Decimal("0.00")
        )
        if new_alloc >= payment.amount:
            payment.status = "MATCHED"
        elif new_alloc > 0:
            payment.status = "PARTIALLY_MATCHED"

        self.db.commit()
        self.db.refresh(payment)
        return payment

    def get_unmatched_payments(self) -> List[Payment]:
        return (
            self.db.query(Payment)
            .options(selectinload(Payment.allocations))
            .filter(Payment.status.in_(["UNMATCHED", "PARTIALLY_MATCHED"]))
            .all()
        )
