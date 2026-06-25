"""
Base service class with cross-cutting concerns:
- Document number generation (number range - SAP NRIV concept)
- Audit log helper
- Event publishing helper
- Actor stamping
"""
from __future__ import annotations

import logging
import re
from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from app.core.database import session_scope
from app.core.events import DomainEvent, publish
from app.models.audit import AuditLog

logger = logging.getLogger("erp.service")


class BaseService:
    """Provides common helpers for all ERP services (ZCL_BASE_SVC)."""

    actor: str = "system"

    def __init__(self, actor: str = "system"):
        self.actor = actor

    # ----------------- Document Numbering (SAP NRIV concept) -----------------
    _RANGE_COUNTERS: dict[str, int] = {}

    @classmethod
    def next_document_number(cls, range_id: str, prefix: str, width: int = 8) -> str:
        """Generate a sequential document number (e.g. RV-2024-0000123)."""
        key = f"{range_id}_{prefix}"
        cls._RANGE_COUNTERS[key] = cls._RANGE_COUNTERS.get(key, 0) + 1
        return f"{prefix}-{date.today().year}-{cls._RANGE_COUNTERS[key]:0{width}d}"

    @staticmethod
    def is_valid_document_number(num: str) -> bool:
        return bool(re.match(r"^[A-Z]{2,4}-\d{4}-\d{6,10}$", num))

    # ----------------- Audit logging (SLG1) -----------------
    def write_audit_log(
        self,
        db: Session,
        event_type: str,
        action: str,
        aggregate_type: Optional[str] = None,
        aggregate_id: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        log = AuditLog(
            actor=self.actor,
            event_type=event_type,
            action=action,
            aggregate_type=aggregate_type,
            aggregate_id=str(aggregate_id) if aggregate_id is not None else None,
            description=description,
        )
        db.add(log)
        db.flush()
        logger.info(
            "AUDIT [%s] %s %s %s",
            self.actor, action, aggregate_type, aggregate_id,
        )

    # ----------------- Event publishing -----------------
    def emit(self, event_type: str, aggregate_type: str, aggregate_id, payload: dict) -> None:
        evt = DomainEvent(
            event_type=event_type,
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            actor=self.actor,
            payload=payload,
        )
        publish(evt)

    # ----------------- Repository helper (DB write) -----------------
    def commit_with_audit(self, db: Session) -> None:
        db.commit()
