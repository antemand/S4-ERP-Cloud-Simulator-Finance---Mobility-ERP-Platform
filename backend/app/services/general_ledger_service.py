"""
GeneralLedgerService (ZCL_GENLEDGER_SVC) - double-entry bookkeeping.
SAP BSEG / F-02 simulation.

Standard SAP Chart of Accounts (simplified German SKR04):
  100000  Bank
  110000  Accounts Receivable
  140000  VAT Receivable (input tax)
  200000  Accounts Payable
  240000  VAT Payable (output tax)
  300000  Equity
  400000  Revenue
  500000  Cost of Services
  800000  Other Revenue
  900000  Other Expense
"""
from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.events import EventTypes
from app.models.general_ledger import GLEntry
from app.services.base import BaseService

logger = logging.getLogger("erp.service.gl")


# ---------- Chart of Accounts (constants) ----------
class GLAccount:
    BANK = "100000"                # Bank account (asset)
    AR = "110000"                  # Accounts Receivable (asset)
    VAT_INPUT = "140000"           # Input tax (asset)
    AP = "200000"                  # Accounts Payable (liability)
    VAT_OUTPUT = "240000"          # Output tax (liability)
    EQUITY = "300000"              # Equity
    REVENUE = "400000"             # Service Revenue
    COGS = "500000"                # Cost of Services
    OTHER_REV = "800000"           # Other Revenue
    OTHER_EXP = "900000"           # Other Expense


class GeneralLedgerService(BaseService):
    def __init__(self, db: Session, actor: str = "system"):
        super().__init__(actor=actor)
        self.db = db

    # ---------- READ ----------
    def get_entries(
        self,
        gl_account: Optional[str] = None,
        customer_id: Optional[int] = None,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        skip: int = 0,
        limit: int = 200,
    ) -> List[GLEntry]:
        q = self.db.query(GLEntry)
        if gl_account:
            q = q.filter(GLEntry.gl_account == gl_account)
        if customer_id:
            q = q.filter(GLEntry.customer_id == customer_id)
        if from_date:
            q = q.filter(GLEntry.posting_date >= from_date)
        if to_date:
            q = q.filter(GLEntry.posting_date <= to_date)
        return (
            q.order_by(GLEntry.posting_date.desc(), GLEntry.document_number.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def account_balance(self, gl_account: str) -> dict:
        rows = self.db.query(
            func.coalesce(func.sum(GLEntry.debit_amount), 0).label("d"),
            func.coalesce(func.sum(GLEntry.credit_amount), 0).label("c"),
        ).filter(GLEntry.gl_account == gl_account).first()
        d = float(rows.d or 0)
        c = float(rows.c or 0)
        return {
            "gl_account": gl_account,
            "debit": round(d, 2),
            "credit": round(c, 2),
            "balance": round(d - c, 2),
        }

    def trial_balance(self) -> List[dict]:
        rows = (
            self.db.query(
                GLEntry.gl_account,
                func.coalesce(func.sum(GLEntry.debit_amount), 0).label("d"),
                func.coalesce(func.sum(GLEntry.credit_amount), 0).label("c"),
            )
            .group_by(GLEntry.gl_account)
            .order_by(GLEntry.gl_account)
            .all()
        )
        return [
            {
                "gl_account": r.gl_account,
                "debit": round(float(r.d or 0), 2),
                "credit": round(float(r.c or 0), 2),
                "balance": round(float((r.d or 0) - (r.c or 0)), 2),
            }
            for r in rows
        ]

    # ---------- POSTING ----------
    def post_document(
        self,
        posting_date: date,
        document_date: date,
        lines: List[dict],
        reference_type: str = "MANUAL",
        reference_id: Optional[int] = None,
        text: Optional[str] = None,
        document_type: str = "SA",
    ) -> str:
        d_total = sum((Decimal(str(ln.get("debit_amount", 0))) for ln in lines), Decimal("0"))
        c_total = sum((Decimal(str(ln.get("credit_amount", 0))) for ln in lines), Decimal("0"))
        if d_total != c_total:
            raise ValueError(f"Document not balanced: debit={d_total}, credit={c_total}")
        if d_total == 0:
            raise ValueError("Zero-value document not allowed")

        document_number = self.next_document_number("BELNR", "GL")
        fiscal_year = posting_date.year
        fiscal_period = posting_date.month

        for i, ln in enumerate(lines, start=1):
            entry = GLEntry(
                document_number=document_number,
                line_number=i,
                posting_date=posting_date,
                document_date=document_date,
                fiscal_year=fiscal_year,
                fiscal_period=fiscal_period,
                gl_account=ln["gl_account"],
                cost_center_id=ln.get("cost_center_id"),
                customer_id=ln.get("customer_id"),
                debit_amount=Decimal(str(ln.get("debit_amount", 0))),
                credit_amount=Decimal(str(ln.get("credit_amount", 0))),
                currency=ln.get("currency", "EUR"),
                amount_in_local_currency=Decimal(str(ln.get("debit_amount", 0)))
                - Decimal(str(ln.get("credit_amount", 0))),
                reference_document_type=reference_type,
                reference_document_id=reference_id,
                text=ln.get("text") or text,
                document_type=document_type,
                created_by=self.actor,
                changed_by=self.actor,
            )
            self.db.add(entry)

        self.write_audit_log(
            self.db,
            event_type="GL_DOCUMENT_POSTED",
            action="POST",
            aggregate_type="GLDocument",
            aggregate_id=document_number,
            description=f"GL doc {document_number} posted, total={d_total}",
        )
        self.db.commit()

        self.emit(
            EventTypes.GL_ENTRY_POSTED,
            aggregate_type="GLDocument",
            aggregate_id=document_number,
            payload={
                "document_number": document_number,
                "amount": float(d_total),
                "lines": len(lines),
                "reference_type": reference_type,
                "reference_id": reference_id,
                "posting_date": posting_date.isoformat(),
            },
        )
        return document_number

    # ---------- HIGH-LEVEL POSTINGS (used by event listeners) ----------

    def post_invoice(self, payload: dict) -> str:
        lines = [
            {
                "gl_account": GLAccount.AR,
                "debit_amount": Decimal(str(payload["gross_amount"])),
                "credit_amount": Decimal("0"),
                "customer_id": payload["customer_id"],
                "cost_center_id": payload.get("cost_center_id"),
                "text": f"Invoice {payload.get('invoice_number', '')}",
            },
            {
                "gl_account": GLAccount.REVENUE,
                "debit_amount": Decimal("0"),
                "credit_amount": Decimal(str(payload["net_amount"])),
                "customer_id": payload["customer_id"],
                "cost_center_id": payload.get("cost_center_id"),
                "text": f"Revenue {payload.get('invoice_number', '')}",
            },
        ]
        if Decimal(str(payload.get("tax_amount") or 0)) > 0:
            lines.append({
                "gl_account": GLAccount.VAT_OUTPUT,
                "debit_amount": Decimal("0"),
                "credit_amount": Decimal(str(payload["tax_amount"])),
                "customer_id": payload["customer_id"],
                "text": "Output VAT",
            })
        return self.post_document(
            posting_date=date.fromisoformat(payload["posting_date"]),
            document_date=date.fromisoformat(payload["posting_date"]),
            lines=lines,
            reference_type="INVOICE",
            reference_id=payload.get("invoice_id") or payload.get("reference_id"),
            text=f"Invoice posting {payload.get('invoice_number', '')}",
        )

    def post_payment(self, payload: dict) -> str:
        lines = [
            {
                "gl_account": GLAccount.BANK,
                "debit_amount": Decimal(str(payload["amount"])),
                "credit_amount": Decimal("0"),
                "customer_id": payload.get("customer_id"),
                "text": f"Payment {payload.get('payment_number', '')}",
            },
            {
                "gl_account": GLAccount.AR,
                "debit_amount": Decimal("0"),
                "credit_amount": Decimal(str(payload["amount"])),
                "customer_id": payload.get("customer_id"),
                "text": f"Customer clearing {payload.get('payment_number', '')}",
            },
        ]
        return self.post_document(
            posting_date=date.fromisoformat(payload["payment_date"]),
            document_date=date.fromisoformat(payload["payment_date"]),
            lines=lines,
            reference_type="PAYMENT",
            reference_id=payload.get("payment_id"),
            text=f"Payment {payload.get('payment_number', '')}",
        )

    def post_subscription(self, payload: dict) -> str:
        """Monthly subscription billing: Debit AR, Credit Revenue."""
        amount = Decimal(str(payload["amount"]))
        return self.post_document(
            posting_date=date.fromisoformat(payload["billing_date"]),
            document_date=date.fromisoformat(payload["billing_date"]),
            lines=[
                {
                    "gl_account": GLAccount.AR,
                    "debit_amount": amount,
                    "credit_amount": Decimal("0"),
                    "customer_id": payload["customer_id"],
                    "text": f"Subscription {payload.get('subscription_number', '')}",
                },
                {
                    "gl_account": GLAccount.OTHER_REV,
                    "debit_amount": Decimal("0"),
                    "credit_amount": amount,
                    "customer_id": payload["customer_id"],
                    "text": f"Subscription revenue {payload.get('subscription_number', '')}",
                },
            ],
            reference_type="SUBSCRIPTION",
            reference_id=payload.get("subscription_id"),
            text=f"Subscription billing {payload.get('subscription_number', '')}",
        )
