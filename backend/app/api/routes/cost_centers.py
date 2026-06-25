"""Cost Center OData routes."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_roles
from app.schemas.cost_center import CostCenterCreate, CostCenterOut, CostCenterUpdate
from app.services.cost_center_service import CostCenterService

router = APIRouter()

@router.get("", response_model=List[CostCenterOut], summary="List cost centers (OData)")
def list_cost_centers(
    search: Optional[str] = None,
    department: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = CostCenterService(db)
    return svc.list(search=search, department=department, status=status, skip=skip, limit=limit)

@router.get("/{cc_id}", response_model=CostCenterOut)
def get_cost_center(
    cc_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = CostCenterService(db)
    cc = svc.get_by_id(cc_id)
    if not cc:
        raise HTTPException(404, "Cost center not found")
    return cc

@router.post("", response_model=CostCenterOut, status_code=201)
def create_cost_center(
    payload: CostCenterCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = CostCenterService(db, actor=user.email)
    try:
        return svc.create(payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.patch("/{cc_id}", response_model=CostCenterOut)
def update_cost_center(
    cc_id: int,
    payload: CostCenterUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    svc = CostCenterService(db, actor=user.email)
    try:
        return svc.update(cc_id, payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e

@router.get("/{cc_id}/utilization", response_model=dict)
def get_utilization(
    cc_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    svc = CostCenterService(db)
    return svc.get_utilization(cc_id)