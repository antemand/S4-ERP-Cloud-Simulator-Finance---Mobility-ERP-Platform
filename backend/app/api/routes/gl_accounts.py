"""General Ledger OData routes."""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user
from app.schemas.general_ledger import GLEntryOut
from app.services.general_ledger_service import GeneralLedgerService

router = APIRouter()


@router.get("/entries", response_model=List[GLEntryOut])
def list_entries(
    gl_account: Optional[str] = None,
    customer_id: Optional[int] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return GeneralLedgerService(db).get_entries(
        gl_account=gl_account,
        customer_id=customer_id,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )


@router.get("/trial-balance")
def trial_balance(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return GeneralLedgerService(db).trial_balance()


@router.get("/{gl_account}/balance")
def account_balance(
    gl_account: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return GeneralLedgerService(db).account_balance(gl_account)
