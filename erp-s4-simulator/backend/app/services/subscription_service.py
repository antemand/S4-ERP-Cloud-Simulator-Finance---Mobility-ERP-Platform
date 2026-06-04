"""
SubscriptionService (ZCL_SUBSCRIPTION_SVC) - vehicle leasing subscriptions.
FINN-inspired all-inclusive subscription model.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from decimal import Decimal
from typing import List, Optional

from dateutil.relativedelta import relativedelta
from sqlalchemy.orm import Session, selectinload

from app.core.events import EventTypes
from app.models.customer import Customer
from app.models.subscription import BillingCycle, Subscription
from app.models.vehicle import Vehicle
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate
from app.services.base import BaseService

logger = logging.getLogger("erp.service.subscription")


class SubscriptionService(BaseService):
    def __init__(self, db: Session, actor: str = "system"):
        super().__init__(actor=actor)
        self.db = db

    # ---------- READ ----------
    def get_by_id(self, sub_id: int) -> Optional[Subscription]:
        return (
            self.db.query(Subscription)
            .options(selectinload(Subscription.billing_cycles))
            .filter(Subscription.id == sub_id)
            .first()
        )

    def get_by_number(self, number: str) -> Optional[Subscription]:
        return (
            self.db.query(Subscription)
            .options(selectinload(Subscription.billing_cycles))
            .filter(Subscription.subscription_number == number)
            .first()
        )

    def list(
        self,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Subscription]:
        q = self.db.query(Subscription).options(selectinload(Subscription.billing_cycles))
        if customer_id:
            q = q.filter(Subscription.customer_id == customer_id)
        if status:
            q = q.filter(Subscription.status == status)
        return q.order_by(Subscription.start_date.desc()).offset(skip).limit(limit).all()

    def count(self, status: Optional[str] = None) -> int:
        q = self.db.query(Subscription)
        if status:
            q = q.filter(Subscription.status == status)
        return q.count()

    # ---------- CREATE ----------
    def create(self, payload: SubscriptionCreate) -> Subscription:
        # Validate customer
        c = self.db.query(Customer).filter(Customer.id == payload.customer_id).first()
        if not c:
            raise ValueError(f"Customer {payload.customer_id} not found")

        # Optional vehicle check
        v = None
        if payload.vehicle_id:
            v = self.db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()
            if not v:
                raise ValueError(f"Vehicle {payload.vehicle_id} not found")
            if v.status != "AVAILABLE":
                raise ValueError(f"Vehicle {v.license_plate} is {v.status}")

        sub = Subscription(
            subscription_number=self.next_document_number("SUB", "SUB"),
            created_by=self.actor,
            changed_by=self.actor,
            status="CREATED",
            **payload.model_dump(),
        )
        self.db.add(sub)
        self.db.flush()
        self.write_audit_log(
            self.db,
            event_type="SUBSCRIPTION_CREATED",
            action="CREATE",
            aggregate_type="Subscription",
            aggregate_id=sub.subscription_number,
        )

        # Auto-generate billing cycles
        self._generate_billing_cycles(sub)

        # Assign vehicle
        if v:
            v.status = "ASSIGNED"
            v.changed_by = self.actor

        self.db.commit()
        self.db.refresh(sub)

        self.emit(
            EventTypes.SUBSCRIPTION_CREATED,
            aggregate_type="Subscription",
            aggregate_id=sub.id,
            payload={
                "subscription_number": sub.subscription_number,
                "customer_id": sub.customer_id,
                "vehicle_id": sub.vehicle_id,
                "monthly_rate": float(sub.monthly_rate),
                "term_months": sub.term_months,
            },
        )
        return sub

    def _generate_billing_cycles(self, sub: Subscription) -> None:
        """Create one BillingCycle per month for the subscription term."""
        cycle_num = 1
        period_start = sub.start_date
        while period_start < sub.end_date:
            period_end = period_start + relativedelta(months=1) - timedelta(days=1)
            if period_end > sub.end_date:
                period_end = sub.end_date
            bc = BillingCycle(
                subscription_id=sub.id,
                cycle_number=cycle_num,
                period_start=period_start,
                period_end=period_end,
                base_amount=sub.monthly_rate,
                usage_amount=Decimal("0.00"),
                total_amount=sub.monthly_rate,
                km_driven=0,
                status="PLANNED",
            )
            self.db.add(bc)
            period_start = period_end + timedelta(days=1)
            cycle_num += 1

    # ---------- ACTIVATE ----------
    def activate(self, sub_id: int) -> Subscription:
        sub = self.get_by_id(sub_id)
        if not sub:
            raise ValueError(f"Subscription {sub_id} not found")
        if sub.status not in ["CREATED", "PAUSED"]:
            raise ValueError(f"Subscription {sub.subscription_number} is {sub.status}")
        sub.status = "ACTIVE"
        sub.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="SUBSCRIPTION_ACTIVATED",
            action="ACTIVATE",
            aggregate_type="Subscription",
            aggregate_id=sub.subscription_number,
        )
        self.db.commit()
        self.db.refresh(sub)

        self.emit(
            EventTypes.SUBSCRIPTION_ACTIVATED,
            aggregate_type="Subscription",
            aggregate_id=sub.id,
            payload={"subscription_number": sub.subscription_number},
        )
        return sub

    # ---------- UPDATE ----------
    def update(self, sub_id: int, payload: SubscriptionUpdate) -> Subscription:
        sub = self.get_by_id(sub_id)
        if not sub:
            raise ValueError(f"Subscription {sub_id} not found")
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(sub, k, v)
        sub.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="SUBSCRIPTION_UPDATED",
            action="UPDATE",
            aggregate_type="Subscription",
            aggregate_id=sub.subscription_number,
        )
        self.db.commit()
        self.db.refresh(sub)
        return sub

    # ---------- TERMINATE ----------
    def terminate(self, sub_id: int, reason: str = "") -> Subscription:
        sub = self.get_by_id(sub_id)
        if not sub:
            raise ValueError(f"Subscription {sub_id} not found")
        sub.status = "TERMINATED"
        sub.notes = (sub.notes or "") + f" | TERMINATED: {reason}"
        sub.changed_by = self.actor
        # Release vehicle
        if sub.vehicle_id:
            v = self.db.query(Vehicle).filter(Vehicle.id == sub.vehicle_id).first()
            if v:
                v.status = "AVAILABLE"
                v.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="SUBSCRIPTION_TERMINATED",
            action="TERMINATE",
            aggregate_type="Subscription",
            aggregate_id=sub.subscription_number,
        )
        self.db.commit()
        self.db.refresh(sub)
        self.emit(
            EventTypes.SUBSCRIPTION_TERMINATED,
            aggregate_type="Subscription",
            aggregate_id=sub.id,
            payload={"subscription_number": sub.subscription_number, "reason": reason},
        )
        return sub

    # ---------- RECORD USAGE ----------
    def record_usage(self, sub_id: int, km: int) -> Subscription:
        sub = self.get_by_id(sub_id)
        if not sub:
            raise ValueError(f"Subscription {sub_id} not found")
        if sub.status != "ACTIVE":
            raise ValueError(f"Subscription is {sub.status}, not ACTIVE")
        # Find current open billing cycle
        bc = (
            self.db.query(BillingCycle)
            .filter(BillingCycle.subscription_id == sub_id)
            .filter(BillingCycle.status == "PLANNED")
            .order_by(BillingCycle.cycle_number.asc())
            .first()
        )
        if not bc:
            raise ValueError("No open billing cycle found")
        bc.km_driven = (bc.km_driven or 0) + km
        over_km = max(0, bc.km_driven - sub.included_km_per_month)
        bc.usage_amount = (Decimal(over_km) * sub.extra_km_rate).quantize(Decimal("0.01"))
        bc.total_amount = (bc.base_amount + bc.usage_amount).quantize(Decimal("0.01"))
        self.db.commit()
        self.db.refresh(sub)

        self.emit(
            EventTypes.USAGE_EVENT_RECORDED,
            aggregate_type="Subscription",
            aggregate_id=sub.id,
            payload={"km": km, "cycle": bc.cycle_number, "extra_cost": float(bc.usage_amount)},
        )
        return sub
