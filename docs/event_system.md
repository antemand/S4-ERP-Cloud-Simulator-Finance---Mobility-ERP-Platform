# Event System

The ERP S/4HANA Cloud Simulator uses an **event-driven** architecture
that mirrors the SAP **Enterprise Event Mesh** / Business Events concept.

## Overview

```
┌────────────────────────┐
│   Service (publisher) │
│  InvoiceService.create │  ──publish──▶  DomainEvent
└────────────────────────┘
                                    │
                                    ▼
                          ┌──────────────────┐
                          │   Event Bus      │  in-process pub/sub
                          │  + Audit Log     │  + append-only log
                          └────────┬─────────┘
                                   │ fan-out
                ┌──────────────────┼──────────────────┐
                ▼                  ▼                  ▼
       ┌──────────────┐  ┌──────────────┐  ┌────────────────┐
       │ GL Posting   │  │ KPI Refresh  │  │ Notification   │
       │ Listener     │  │ Listener     │  │ Listener       │
       └──────────────┘  └──────────────┘  └────────────────┘
```

## Event types

| Event                  | Publisher                | Listeners                              |
|------------------------|--------------------------|----------------------------------------|
| `invoice_created`      | `InvoiceService.create`  | Audit, KPI, Notification              |
| `invoice_posted`       | `InvoiceService.post`    | **GL Posting**, Audit, KPI             |
| `payment_received`     | `PaymentService.create`  | **GL Posting**, Audit, KPI             |
| `payment_matched`      | `PaymentService.create`  | Notification, KPI                      |
| `customer_created`     | `CustomerService.create` | Audit                                  |
| `customer_updated`     | `CustomerService.update` | Audit                                  |
| `cost_center_updated`  | `CostCenterService`      | Audit, KPI                             |
| `subscription_created` | `SubscriptionService`    | Audit, Notification, KPI              |
| `subscription_activated` | `SubscriptionService`  | KPI                                    |
| `subscription_terminated`| `SubscriptionService`  | KPI                                    |
| `gl_entry_posted`      | `GeneralLedgerService`   | Audit, KPI                             |
| `kpi_refreshed`        | KPI listener             | (none)                                 |
| `anomaly_detected`     | (anomaly service)       | Notification                           |
| `usage_event_recorded` | `SubscriptionService`    | Audit                                  |
| `api_call`             | HTTP middleware          | (analytics)                            |

## Domain event envelope

Every event is wrapped in a `DomainEvent` dataclass:

```python
@dataclass
class DomainEvent:
    event_id: str              # UUID v4
    event_type: str            # e.g. "invoice_created"
    occurred_at: str           # ISO-8601 UTC timestamp
    aggregate_type: str        # "Invoice", "Payment", ...
    aggregate_id: Any          # primary key
    actor: str                 # user email / "system"
    payload: Dict[str, Any]    # event-specific data
```

## Publishing

Services call `self.emit(event_type, aggregate_type, aggregate_id, payload)`,
which is defined on `BaseService`:

```python
def emit(self, event_type, aggregate_type, aggregate_id, payload):
    evt = DomainEvent(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        actor=self.actor,
        payload=payload,
    )
    publish(evt)  # synchronous dispatch
```

The event bus stores the event in an in-memory ring buffer (for the
audit UI) and synchronously invokes all registered handlers.

## Listening

Listeners are registered in `app/events/listeners.py:register_all_listeners()`
at app startup. Example:

```python
def on_invoice_posted(event: DomainEvent) -> None:
    payload = event.payload
    with session_scope() as db:
        gl = GeneralLedgerService(db, actor=event.actor)
        gl.post_invoice(payload)
        # the GL service emits its own `gl_entry_posted` event
```

Important rules:

1. **Listeners must be idempotent** — they may be retried.
2. **Listeners must use their own session** — never the publisher's.
3. **Listener failures are logged but don't fail the publisher** — the
   ERP write has already been committed.

## Sync vs async dispatch

- `publish()` — synchronous (default). All listeners run in-line.
  This guarantees that by the time the HTTP response returns, all
  downstream effects (GL posting, KPI refresh) have occurred.

- `publish_async()` — background thread. Used by the HTTP middleware
  for `api_call` events (no business impact, just telemetry).

In production with a real broker, both would be replaced by the
broker's at-least-once delivery semantics.

## How a request flows through events

Example: `POST /odata/invoices/{id}/post`

```
1. Route handler invokes InvoiceService.post(id)
2. InvoiceService updates invoice.status = "POSTED"
3. InvoiceService writes AuditLog "INVOICE_POSTED"
4. InvoiceService.commit()
5. InvoiceService.emit("invoice_posted", "Invoice", id, payload)
6. Event bus invokes listeners:
   ├─ on_invoice_posted:
   │     opens new DB session
   │     calls GeneralLedgerService.post_invoice(payload)
   │     ├─ validates debit == credit
   │     ├─ inserts GLEntry rows
   │     ├─ writes AuditLog "GL_DOCUMENT_POSTED"
   │     └─ emits "gl_entry_posted" event
   │           └─ on_gl_entry_posted → AuditLog + KPI refresh
   ├─ on_invoice_posted_notify: log "Invoice posted"
   └─ on_any_event_kpi_refresh: DuckAnalytics.refresh_all_kpis()
7. HTTP response returns to client with the updated Invoice
```

## Replace with real Enterprise Event Mesh

To migrate from in-process to a real broker:

1. Implement an `EventMeshClient` adapter (already started in
   `app/integration/event_mesh.py`).
2. Replace `publish()` with `publish_async()` to a Kafka / RabbitMQ topic.
3. Move listeners to a Celery worker that subscribes to the same topic.
4. Add a transactional outbox table so events are not lost on broker
   failure.

## Audit trail (SLG1 equivalent)

Every write produces:
- A `DomainEvent` published on the bus
- An `AuditLog` row in PostgreSQL (`audit_logs` table)

The `AuditPage` UI shows both. They are conceptually similar but stored
differently:
- `audit_logs` is persistent (survives restart, queryable by SQL)
- The in-memory event log is ephemeral (last 200 events)

For production, the in-memory log should be replaced with a
streaming consumer (e.g. Kafka topic → Data Lake).
