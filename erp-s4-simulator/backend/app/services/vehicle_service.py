"""
VehicleService (ZCL_VEHICLE_SVC) - vehicle master data.
SAP EQUI / vehicle master simulation.
"""
from __future__ import annotations

import logging
from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleCreate, VehicleUpdate
from app.services.base import BaseService

logger = logging.getLogger("erp.service.vehicle")


class VehicleService(BaseService):
    def __init__(self, db: Session, actor: str = "system"):
        super().__init__(actor=actor)
        self.db = db

    def get_by_id(self, vehicle_id: int) -> Optional[Vehicle]:
        return self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()

    def get_by_vin(self, vin: str) -> Optional[Vehicle]:
        return self.db.query(Vehicle).filter(Vehicle.vin == vin).first()

    def list(
        self,
        search: Optional[str] = None,
        status: Optional[str] = None,
        fuel_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Vehicle]:
        q = self.db.query(Vehicle)
        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(
                    Vehicle.make.ilike(like),
                    Vehicle.model.ilike(like),
                    Vehicle.vin.ilike(like),
                    Vehicle.license_plate.ilike(like),
                )
            )
        if status:
            q = q.filter(Vehicle.status == status)
        if fuel_type:
            q = q.filter(Vehicle.fuel_type == fuel_type)
        return (
            q.order_by(Vehicle.make.asc(), Vehicle.model.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count(self, status: Optional[str] = None) -> int:
        q = self.db.query(Vehicle)
        if status:
            q = q.filter(Vehicle.status == status)
        return q.count()

    def create(self, payload: VehicleCreate) -> Vehicle:
        if self.get_by_vin(payload.vin):
            raise ValueError(f"Vehicle with VIN {payload.vin} already exists")
        v = Vehicle(
            created_by=self.actor,
            changed_by=self.actor,
            **payload.model_dump(),
        )
        self.db.add(v)
        self.db.flush()
        self.write_audit_log(
            self.db,
            event_type="VEHICLE_CREATED",
            action="CREATE",
            aggregate_type="Vehicle",
            aggregate_id=v.vin,
        )
        self.db.commit()
        self.db.refresh(v)
        return v

    def update(self, vehicle_id: int, payload: VehicleUpdate) -> Vehicle:
        v = self.get_by_id(vehicle_id)
        if not v:
            raise ValueError(f"Vehicle {vehicle_id} not found")
        for k, val in payload.model_dump(exclude_unset=True).items():
            setattr(v, k, val)
        v.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="VEHICLE_UPDATED",
            action="UPDATE",
            aggregate_type="Vehicle",
            aggregate_id=v.vin,
        )
        self.db.commit()
        self.db.refresh(v)
        return v

    def assign_to_subscription(self, vehicle_id: int) -> Vehicle:
        v = self.get_by_id(vehicle_id)
        if not v:
            raise ValueError(f"Vehicle {vehicle_id} not found")
        if v.status not in ["AVAILABLE"]:
            raise ValueError(f"Vehicle {v.license_plate} is {v.status} - cannot assign")
        v.status = "ASSIGNED"
        v.changed_by = self.actor
        self.db.commit()
        return v

    def release_from_subscription(self, vehicle_id: int) -> Vehicle:
        v = self.get_by_id(vehicle_id)
        if not v:
            raise ValueError(f"Vehicle {vehicle_id} not found")
        v.status = "AVAILABLE"
        v.changed_by = self.actor
        self.db.commit()
        return v
