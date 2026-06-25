"""Vehicle OData routes."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_roles
from app.schemas.vehicle import VehicleCreate, VehicleOut, VehicleUpdate
from app.services.vehicle_service import VehicleService

router = APIRouter()


@router.get("", response_model=List[VehicleOut])
def list_vehicles(
    search: Optional[str] = None,
    status: Optional[str] = None,
    fuel_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return VehicleService(db).list(
        search=search, status=status, fuel_type=fuel_type, skip=skip, limit=limit
    )


@router.get("/{vehicle_id}", response_model=VehicleOut)
def get_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    v = VehicleService(db).get_by_id(vehicle_id)
    if not v:
        raise HTTPException(404, "Vehicle not found")
    return v


@router.post("", response_model=VehicleOut, status_code=201)
def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    try:
        return VehicleService(db, actor=user.email).create(payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.patch("/{vehicle_id}", response_model=VehicleOut)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    try:
        return VehicleService(db, actor=user.email).update(vehicle_id, payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
