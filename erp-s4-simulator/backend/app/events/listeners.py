"""
Domain event listeners.

Each listener subscribes to a specific event type and reacts by:
  - Posting to GL
  - Refreshing analytics
  - Sending notifications
  - Triggering cascading events

This decouples services from downstream concerns (Clean Core principle).
"""
from __future__ import annotations

import logging

from app.core.database import session_scope
from app.core.events import DomainEvent, EventTypes, subscribe
from app.services.general_ledger_service import GeneralLedgerService
from app.services.cost_center_service import CostCenterService

logger = logging.getLogger("erp.events.listeners")


# ---------- GL posting listener ----------
def on_invoice_posted(event: DomainEvent) -> None:
    """When an invoice is posted, post the corresponding GL document."""
    payload = event.payload
    if not payload.get("gross_amount"):
        return
    with session_scope() as db:
        try:
            gl = GeneralLedgerService(db, actor=event.actor)
            gl.post_invoice(payload)
            logger.info("GL posting done for invoice %s", payload.get("invoice_number"))
        except Exception:  # noqa: BLE001
            logger.exception("GL posting failed for invoice %s", payload.get("invoice_number"))


def on_payment_received(event: DomainEvent) -> None:
    """When a payment is received, post the corresponding GL document."""
    payload = event.payload
    with session_scope() as db:
        try:
            gl = GeneralLedgerService(db, actor=event.actor)
            gl.post_payment(payload)
            logger.info("GL posting done for payment %s", payload.get("payment_number"))
        except Exception:  # noqa: BLE001
            logger.exception("GL posting failed for payment %s", payload.get("payment_number"))


# ---------- Cost center consumption listener ----------
def on_cost_center_updated(event: DomainEvent) -> None:
    """Just logs the update - real systems would also trigger alerts."""
    logger.info("Cost center %s updated: %s", event.aggregate_id, event.payload)


# ---------- Notification (mock) ----------
def on_invoice_created_notify(event: DomainEvent) -> None:
    logger.info("[NOTIFY] Invoice created: %s (customer=%s)",
                event.payload.get("invoice_number"), event.payload.get("customer_id"))


def on_payment_received_notify(event: DomainEvent) -> None:
    logger.info("[NOTIFY] Payment received: %s amount=%.2f",
                event.payload.get("payment_number"), event.payload.get("amount", 0))


def on_subscription_created_notify(event: DomainEvent) -> None:
    logger.info("[NOTIFY] Subscription created: %s", event.payload.get("subscription_number"))


# ---------- Analytics refresh listener ----------
def on_any_event_kpi_refresh(event: DomainEvent) -> None:
    """Trigger KPI recomputation in DuckDB (heavy operation - throttled in real systems)."""
    from app.analytics.duck import DuckAnalytics
    try:
        with DuckAnalytics() as duck:
            duck.refresh_all_kpis()
        logger.debug("KPI cache refreshed after event %s", event.event_type)
    except Exception:  # noqa: BLE001
        logger.exception("KPI refresh failed (non-fatal)")


# ---------- Registration ----------
def register_all_listeners() -> None:
    """Wire all listeners (idempotent)."""
    subscribe(EventTypes.INVOICE_POSTED, on_invoice_posted)
    subscribe(EventTypes.PAYMENT_RECEIVED, on_payment_received)
    subscribe(EventTypes.COST_CENTER_UPDATED, on_cost_center_updated)

    subscribe(EventTypes.INVOICE_CREATED, on_invoice_created_notify)
    subscribe(EventTypes.PAYMENT_RECEIVED, on_payment_received_notify)
    subscribe(EventTypes.PAYMENT_MATCHED, on_payment_received_notify)
    subscribe(EventTypes.SUBSCRIPTION_CREATED, on_subscription_created_notify)

    # KPI refresh on key write events
    for evt in [
        EventTypes.INVOICE_CREATED,
        EventTypes.INVOICE_POSTED,
        EventTypes.PAYMENT_RECEIVED,
        EventTypes.PAYMENT_MATCHED,
        EventTypes.SUBSCRIPTION_CREATED,
        EventTypes.COST_CENTER_UPDATED,
    ]:
        subscribe(evt, on_any_event_kpi_refresh)

    logger.info("All domain event listeners registered")
