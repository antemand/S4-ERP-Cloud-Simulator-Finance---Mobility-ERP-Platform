"""Customer OData routes."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_roles
from app.schemas.customer import CustomerCreate, CustomerOut, CustomerUpdate
from app.services.customer_service import CustomerService

router = APIRouter()


@router.get("", response_model=List[CustomerOut], summary="List customers (OData)")
def list_customers(
    search: Optional[str] = None,
    status: Optional[str] = None,
    segment: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = CustomerService(db)
    return svc.list(search=search, status=status, segment=segment, skip=skip, limit=limit)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = CustomerService(db)
    c = svc.get_by_id(customer_id)
    if not c:
        raise HTTPException(404, "Customer not found")
    return c


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = CustomerService(db, actor=user.email)
    try:
        return svc.create(payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = CustomerService(db, actor=user.email)
    try:
        return svc.update(customer_id, payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
