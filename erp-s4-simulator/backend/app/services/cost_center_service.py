"""
CostCenterService (ZCL_COSTCENTER_SVC) - master data + budget consumption.
SAP KOSTL + CSKS + CO-PA simulation.
"""
from __future__ import annotations

import logging
from datetime import date as _date
from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.events import EventTypes
from app.models.cost_center import CostCenter
from app.schemas.cost_center import CostCenterCreate, CostCenterUpdate
from app.services.base import BaseService

logger = logging.getLogger("erp.service.costcenter")


class CostCenterService(BaseService):
    def __init__(self, db: Session, actor: str = "system"):
        super().__init__(actor=actor)
        self.db = db

    # ---------- READ ----------
    def get_by_id(self, cc_id: int) -> Optional[CostCenter]:
        return self.db.query(CostCenter).filter(CostCenter.id == cc_id).first()

    def get_by_code(self, code: str) -> Optional[CostCenter]:
        return self.db.query(CostCenter).filter(CostCenter.cost_center_code == code).first()

    def list(
        self,
        search: Optional[str] = None,
        department: Optional[str] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[CostCenter]:
        q = self.db.query(CostCenter)
        if search:
            like = f"%{search}%"
            q = q.filter(or_(CostCenter.name.ilike(like), CostCenter.cost_center_code.ilike(like)))
        if department:
            q = q.filter(CostCenter.department == department)
        if status:
            q = q.filter(CostCenter.status == status)
        return q.order_by(CostCenter.cost_center_code.asc()).offset(skip).limit(limit).all()

    def count(self) -> int:
        return self.db.query(CostCenter).count()

    # ---------- CREATE ----------
    def create(self, payload: CostCenterCreate) -> CostCenter:
        cc = CostCenter(
            cost_center_code=self.next_document_number("KOSTL", "CC"),
            created_by=self.actor,
            changed_by=self.actor,
            **payload.model_dump(),
        )
        self.db.add(cc)
        self.db.flush()
        self.write_audit_log(
            self.db,
            event_type="COST_CENTER_CREATED",
            action="CREATE",
            aggregate_type="CostCenter",
            aggregate_id=cc.cost_center_code,
        )
        self.db.commit()
        self.db.refresh(cc)
        return cc

    # ---------- UPDATE ----------
    def update(self, cc_id: int, payload: CostCenterUpdate) -> CostCenter:
        cc = self.get_by_id(cc_id)
        if not cc:
            raise ValueError(f"Cost center {cc_id} not found")
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(cc, k, v)
        cc.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="COST_CENTER_UPDATED",
            action="UPDATE",
            aggregate_type="CostCenter",
            aggregate_id=cc.cost_center_code,
        )
        self.db.commit()
        self.db.refresh(cc)

        self.emit(
            EventTypes.COST_CENTER_UPDATED,
            aggregate_type="CostCenter",
            aggregate_id=cc.id,
            payload={
                "code": cc.cost_center_code,
                "consumed": float(cc.consumed_budget),
                "budget": float(cc.annual_budget),
            },
        )
        return cc

    # ---------- BUDGET ----------
    def consume_budget(self, cc_code: str, amount: float) -> CostCenter:
        cc = self.get_by_code(cc_code)
        if not cc:
            raise ValueError(f"Cost center {cc_code} not found")
        cc.consumed_budget = (cc.consumed_budget or 0) + amount
        cc.changed_by = self.actor
        self.db.flush()
        return cc

    def get_utilization(self, cc_id: int) -> dict:
        cc = self.get_by_id(cc_id)
        if not cc:
            return {}
        budget = float(cc.annual_budget)
        consumed = float(cc.consumed_budget)
        return {
            "code": cc.cost_center_code,
            "name": cc.name,
            "annual_budget": budget,
            "consumed_budget": consumed,
            "remaining": budget - consumed,
            "utilization_pct": round((consumed / budget * 100) if budget else 0, 2),
        }
