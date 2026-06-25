"""
Shared mixins for SQLAlchemy models - mirrors SAP timestamp fields (ERDAT, ERZET, AEDAT, AEZET, ERNAM).
"""
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, String, func


def utcnow() -> datetime:
    return datetime.now(tz=timezone.utc).replace(tzinfo=None)


class TimestampMixin:
    """Standard ERP timestamp fields."""
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)
    updated_at = Column(
        DateTime,
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )
    created_by = Column(String(120), default="system", nullable=False)
    changed_by = Column(String(120), default="system", nullable=False)
