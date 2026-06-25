"""General Ledger Entry - SAP BSEG / AC_DOCA simulation (double-entry postings)."""
from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models._base import TimestampMixin


class GLEntry(Base, TimestampMixin):
    """Single line of a double-entry accounting document.

    A complete document is a pair (debit + credit) with the same document_number.
    """
    __tablename__ = "gl_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_number = Column(String(30), nullable=False, index=True)  # BELNR
    line_number = Column(Integer, nullable=False)
    posting_date = Column(Date, nullable=False, index=True)
    document_date = Column(Date, nullable=False)
    fiscal_year = Column(Integer, nullable=False, index=True)
    fiscal_period = Column(Integer, nullable=False, index=True)

    gl_account = Column(String(20), nullable=False, index=True)  # HKONT
    cost_center_id = Column(Integer, ForeignKey("cost_centers.id"), nullable=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True, index=True)

    debit_amount = Column(Numeric(18, 2), default=0, nullable=False)
    credit_amount = Column(Numeric(18, 2), default=0, nullable=False)
    currency = Column(String(3), default="EUR", nullable=False)
    amount_in_local_currency = Column(Numeric(18, 2), default=0, nullable=False)

    # Reference to source (invoice, payment, subscription)
    reference_document_type = Column(String(20), nullable=True)  # INVOICE | PAYMENT | SUBSCRIPTION
    reference_document_id = Column(Integer, nullable=True, index=True)

    text = Column(String(255), nullable=True)  # BKTXT
    document_type = Column(String(10), default="SA", nullable=False)  # SA=GL doc, KR=Vendor, DR=Customer
    company_code = Column(String(10), default="1000", nullable=False)
