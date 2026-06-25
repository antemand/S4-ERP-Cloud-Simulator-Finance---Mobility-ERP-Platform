"""Payment OData routes."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_roles
from app.schemas.payment import PaymentCreate, PaymentOut
from app.services.payment_service import PaymentService

router = APIRouter()

@router.get("", response_model=List[PaymentOut], summary="List payments (OData)")
def list_payments(
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = PaymentService(db)
    return svc.list(customer_id=customer_id, status=status, skip=skip, limit=limit)

@router.get("/{payment_id}", response_model=PaymentOut)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = PaymentService(db)
    pay = svc.get_by_id(payment_id)
    if not pay:
        raise HTTPException(404, "Payment not found")
    return pay

@router.post("", response_model=PaymentOut, status_code=201)
def create_payment(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = PaymentService(db, actor=user.email)
    try:
        return svc.create(payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.post("/{payment_id}/match", response_model=PaymentOut)
def match_payment(
    payment_id: int,
    allocations: List[dict],
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = PaymentService(db, actor=user.email)
    try:
        return svc.match_payment(payment_id, allocations)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.get("/unmatched", response_model=List[PaymentOut])
def list_unmatched_payments(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = PaymentService(db)
    return svc.get_unmatched_payments()