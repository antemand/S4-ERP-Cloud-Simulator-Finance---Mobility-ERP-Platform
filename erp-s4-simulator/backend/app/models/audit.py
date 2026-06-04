"""Audit log - append-only (SLG1 + change log)."""
from sqlalchemy import Column, DateTime, Integer, String, Text

from app.core.database import Base
from app.models._base import utcnow


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=utcnow, nullable=False, index=True)
    actor = Column(String(120), default="system", nullable=False, index=True)
    event_type = Column(String(80), nullable=False, index=True)
    aggregate_type = Column(String(80), nullable=True, index=True)
    aggregate_id = Column(String(80), nullable=True, index=True)
    action = Column(String(40), nullable=False)  # CREATE | UPDATE | DELETE | LOGIN | EXPORT
    description = Column(Text, nullable=True)
