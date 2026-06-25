"""Invoice OData routes."""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_roles
from app.schemas.invoice import InvoiceCreate, InvoiceOut, InvoiceUpdate
from app.services.invoice_service import InvoiceService

router = APIRouter()

@router.get("", response_model=List[InvoiceOut], summary="List invoices (OData)")
def list_invoices(
    search: Optional[str] = None,
    status: Optional[str] = None,
    customer_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = InvoiceService(db)
    return svc.list(search=search, status=status, customer_id=customer_id, skip=skip, limit=limit)

@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = InvoiceService(db)
    inv = svc.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    return inv

@router.post("", response_model=InvoiceOut, status_code=201)
def create_invoice(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = InvoiceService(db, actor=user.email)
    try:
        return svc.create(payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.post("/{invoice_id}/post", response_model=InvoiceOut)
def post_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = InvoiceService(db, actor=user.email)
    try:
        return svc.post(invoice_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.patch("/{invoice_id}", response_model=InvoiceOut)
def update_invoice(
    invoice_id: int,
    payload: InvoiceUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = InvoiceService(db, actor=user.email)
    try:
        return svc.update(invoice_id, payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.post("/{invoice_id}/cancel", response_model=InvoiceOut)
def cancel_invoice(
    invoice_id: int,
    reason: str = "Cancelled by user",
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = InvoiceService(db, actor=user.email)
    try:
        return svc.cancel(invoice_id, reason)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.get("/outstanding", response_model=List[InvoiceOut])
def list_outstanding_invoices(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = InvoiceService(db)
    return svc.outstanding_invoices()

@router.get("/overdue", response_model=List[InvoiceOut])
def list_overdue_invoices(
    as_of: Optional[date] = None,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = InvoiceService(db)
    return svc.overdue_invoices(as_of=as_of)

@router.get("/aged-report", response_model=dict)
def aged_outstanding_report(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = InvoiceService(db)
    return svc.aged_outstanding_report()