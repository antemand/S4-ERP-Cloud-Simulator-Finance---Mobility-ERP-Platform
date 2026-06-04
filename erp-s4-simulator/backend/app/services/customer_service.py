"""
CustomerService (ZCL_CUSTOMER_SVC) - master data operations.
SAP BP (Business Partner) + KNA1 simulation.
"""
from __future__ import annotations

import logging
from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.events import EventTypes
from app.models.customer import Customer
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services.base import BaseService

logger = logging.getLogger("erp.service.customer")


class CustomerService(BaseService):
    def __init__(self, db: Session, actor: str = "system"):
        super().__init__(actor=actor)
        self.db = db

    # ---------- READ ----------
    def get_by_id(self, customer_id: int) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.id == customer_id).first()

    def get_by_number(self, customer_number: str) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.customer_number == customer_number).first()

    def list(
        self,
        search: Optional[str] = None,
        status: Optional[str] = None,
        segment: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Customer]:
        q = self.db.query(Customer)
        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(
                    Customer.name.ilike(like),
                    Customer.customer_number.ilike(like),
                    Customer.email.ilike(like),
                    Customer.city.ilike(like),
                )
            )
        if status:
            q = q.filter(Customer.status == status)
        if segment:
            q = q.filter(Customer.customer_segment == segment)
        return q.order_by(Customer.name.asc()).offset(skip).limit(limit).all()

    def count(self, status: Optional[str] = None) -> int:
        q = self.db.query(Customer)
        if status:
            q = q.filter(Customer.status == status)
        return q.count()

    # ---------- CREATE ----------
    def create(self, payload: CustomerCreate) -> Customer:
        # Validate
        existing = self.db.query(Customer).filter(Customer.email == payload.email).first() \
            if payload.email else None
        if existing:
            raise ValueError(f"Customer with email {payload.email} already exists")

        customer = Customer(
            customer_number=self.next_document_number("BP", "C"),
            created_by=self.actor,
            changed_by=self.actor,
            **payload.model_dump(),
        )
        self.db.add(customer)
        self.db.flush()
        self.write_audit_log(
            self.db,
            event_type="CUSTOMER_CREATED",
            action="CREATE",
            aggregate_type="Customer",
            aggregate_id=customer.customer_number,
            description=f"Customer {customer.name} created",
        )
        self.db.commit()
        self.db.refresh(customer)

        self.emit(
            EventTypes.CUSTOMER_CREATED,
            aggregate_type="Customer",
            aggregate_id=customer.id,
            payload={"customer_number": customer.customer_number, "name": customer.name},
        )
        return customer

    # ---------- UPDATE ----------
    def update(self, customer_id: int, payload: CustomerUpdate) -> Customer:
        c = self.get_by_id(customer_id)
        if not c:
            raise ValueError(f"Customer {customer_id} not found")
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(c, k, v)
        c.changed_by = self.actor
        self.write_audit_log(
            self.db,
            event_type="CUSTOMER_UPDATED",
            action="UPDATE",
            aggregate_type="Customer",
            aggregate_id=c.customer_number,
        )
        self.db.commit()
        self.db.refresh(c)

        self.emit(
            EventTypes.CUSTOMER_UPDATED,
            aggregate_type="Customer",
            aggregate_id=c.id,
            payload={"customer_number": c.customer_number, "changes": list(payload.model_dump(exclude_unset=True).keys())},
        )
        return c
