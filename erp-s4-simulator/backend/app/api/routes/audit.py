"""Audit log + system events viewer."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.events import recent_events
from app.core.security import CurrentUser, Role, get_current_user, require_roles
from app.models.audit import AuditLog

router = APIRouter()


@router.get("/logs")
def audit_logs(
    event_type: Optional[str] = None,
    actor: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    q = db.query(AuditLog)
    if event_type:
        q = q.filter(AuditLog.event_type == event_type)
    if actor:
        q = q.filter(AuditLog.actor == actor)
    rows = q.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id": r.id,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            "actor": r.actor,
            "event_type": r.event_type,
            "action": r.action,
            "aggregate_type": r.aggregate_type,
            "aggregate_id": r.aggregate_id,
            "description": r.description,
        }
        for r in rows
    ]


@router.get("/events")
def events(
    limit: int = Query(100, ge=1, le=500),
    _: CurrentUser = Depends(get_current_user),
):
    """Recent in-process domain events (event bus replay)."""
    return recent_events(limit=limit)
