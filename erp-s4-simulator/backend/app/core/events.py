"""
In-process domain event bus.

Simulates SAP Business Events / Enterprise Event Mesh.
- Publishers: services publish domain events
- Subscribers: listeners (GL, KPI, audit, notification) react asynchronously

In production this would be a Kafka / RabbitMQ topic; here we use a
sync in-process dispatcher with a pub/sub registry.
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("erp.events")


@dataclass
class DomainEvent:
    """Base structure for every domain event (IDoc-style)."""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = ""
    occurred_at: str = field(
        default_factory=lambda: datetime.now(tz=timezone.utc).isoformat()
    )
    aggregate_type: str = ""
    aggregate_id: Optional[Any] = None
    actor: str = "system"
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "occurred_at": self.occurred_at,
            "aggregate_type": self.aggregate_type,
            "aggregate_id": self.aggregate_id,
            "actor": self.actor,
            "payload": self.payload,
        }


# ---- Registry ----
Subscribers = Dict[str, List[Callable[[DomainEvent], None]]]
_in_memory_log: List[DomainEvent] = []
_subscribers: Subscribers = {}
_lock = threading.Lock()


def subscribe(event_type: str, handler: Callable[[DomainEvent], None]) -> None:
    """Register a handler for a given event type."""
    with _lock:
        _subscribers.setdefault(event_type, []).append(handler)
    logger.debug("Subscribed %s to %s", handler.__name__, event_type)


def publish(event: DomainEvent) -> None:
    """Publish a domain event. Synchronous dispatch (deterministic for ERP)."""
    with _lock:
        _in_memory_log.append(event)
    handlers = _subscribers.get(event.event_type, [])
    logger.info("Event %s id=%s handlers=%d", event.event_type, event.event_id, len(handlers))
    for h in handlers:
        try:
            h(event)
        except Exception:  # noqa: BLE001
            logger.exception("Handler %s failed for event %s", h.__name__, event.event_type)


def publish_async(event: DomainEvent) -> None:
    """Fire-and-forget background dispatch."""
    t = threading.Thread(target=publish, args=(event,), daemon=True)
    t.start()


def recent_events(limit: int = 100) -> List[Dict[str, Any]]:
    """Return recent in-memory events (for audit UI)."""
    return [e.to_dict() for e in _in_memory_log[-limit:][::-1]]


# ---------------- Standard event types ----------------
class EventTypes:
    INVOICE_CREATED = "invoice_created"
    INVOICE_POSTED = "invoice_posted"
    PAYMENT_RECEIVED = "payment_received"
    PAYMENT_MATCHED = "payment_matched"
    CUSTOMER_CREATED = "customer_created"
    CUSTOMER_UPDATED = "customer_updated"
    COST_CENTER_UPDATED = "cost_center_updated"
    SUBSCRIPTION_CREATED = "subscription_created"
    SUBSCRIPTION_ACTIVATED = "subscription_activated"
    SUBSCRIPTION_TERMINATED = "subscription_terminated"
    GL_ENTRY_POSTED = "gl_entry_posted"
    KPI_REFRESHED = "kpi_refreshed"
    ANOMALY_DETECTED = "anomaly_detected"
    USAGE_EVENT_RECORDED = "usage_event_recorded"
