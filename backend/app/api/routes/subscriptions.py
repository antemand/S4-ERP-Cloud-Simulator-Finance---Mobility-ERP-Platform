"""Subscription OData routes."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, Role, get_current_user, require_roles
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionOut,
    SubscriptionUpdate,
)
from app.services.subscription_service import SubscriptionService

router = APIRouter()


@router.get("", response_model=List[SubscriptionOut])
def list_subscriptions(
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return SubscriptionService(db).list(
        customer_id=customer_id, status=status, skip=skip, limit=limit
    )


@router.get("/{sub_id}", response_model=SubscriptionOut)
def get_sub(
    sub_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    s = SubscriptionService(db).get_by_id(sub_id)
    if not s:
        raise HTTPException(404, "Subscription not found")
    return s


@router.post("", response_model=SubscriptionOut, status_code=201)
def create_sub(
    payload: SubscriptionCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    try:
        return SubscriptionService(db, actor=user.email).create(payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/{sub_id}/activate", response_model=SubscriptionOut)
def activate_sub(
    sub_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    try:
        return SubscriptionService(db, actor=user.email).activate(sub_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/{sub_id}/terminate", response_model=SubscriptionOut)
def terminate_sub(
    sub_id: int,
    reason: str = Query(""),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN)),
):
    try:
        return SubscriptionService(db, actor=user.email).terminate(sub_id, reason=reason)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/{sub_id}/usage", response_model=SubscriptionOut)
def record_usage(
    sub_id: int,
    km: int = Query(..., ge=0),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    try:
        return SubscriptionService(db, actor=user.email).record_usage(sub_id, km)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.patch("/{sub_id}", response_model=SubscriptionOut)
def update_sub(
    sub_id: int,
    payload: SubscriptionUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles(Role.ADMIN, Role.ANALYST)),
):
    try:
        return SubscriptionService(db, actor=user.email).update(sub_id, payload)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
