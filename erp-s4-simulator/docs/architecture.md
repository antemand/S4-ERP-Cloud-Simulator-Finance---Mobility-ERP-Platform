# Architecture

## SAP S/4HANA Cloud Clean Core

The system strictly implements SAP's **Clean Core** principles: a modular,
event-driven, layered architecture where business logic is independent of
infrastructure and integrations are extensions.

```
┌─────────────────────────────────────────────────────────────────────┐
│  CLIENTS                                                            │
│  React + TypeScript + Vite (SAP Fiori-inspired UI)                │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  OData V4 / HTTPS / JWT
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  API LAYER (FastAPI)                                                │
│  Pure HTTP marshaling - no business logic.                          │
│  Routes mirror ABAP function modules (ZCL_*).                      │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  delegates to
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  SERVICE LAYER (ABAP-style ZCL_* classes in Python)                │
│  • All business rules & validation                                  │
│  • Orchestrates cross-aggregate flows                              │
│  • Publishes domain events                                          │
│  • Owns ERP semantics (Clean Core - no infra leakage)              │
└──┬──────────────┬──────────────┬──────────────┬─────────────────────┘
   │              │              │              │
   │ publishes    │ emits        │ triggers     │
   ▼              ▼              ▼              ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  Event Bus       │ │  Data Layer      │ │  Analytics Layer │
│  (in-process +   │ │  PostgreSQL      │ │  DuckDB          │
│   event mesh)    │ │  (OLTP)          │ │  (OLAP)          │
└──────┬───────────┘ └──────────────────┘ └──────────────────┘
       │ triggers                ▲                  ▲
       ▼                         │                  │
┌──────────────────────────────────────────────────────────┐
│  DOWNSTREAM CONSUMERS (event listeners)                  │
│  • GL Posting  • KPI Refresh  • Audit  • Notifications  │
└──────────────────────────────────────────────────────────┘
       ▲
       │ powers
┌──────────────────────────────────────────────────────────┐
│  AI / ML LAYER                                           │
│  NL→SQL Copilot with read-only guardrails, insights      │
└──────────────────────────────────────────────────────────┘
       ▲
       │ consumes
┌──────────────────────────────────────────────────────────┐
│  INTEGRATION LAYER (SAP BTP side-by-side)                │
│  Webhook out • RFC mock • Event Mesh • File drop         │
└──────────────────────────────────────────────────────────────────────────┘
```

## Key design decisions

### 1. Strict separation of concerns

The FastAPI `api/routes/*.py` files only:
- Validate the HTTP request shape via Pydantic
- Call into the service layer
- Return the response model

**They do not contain any business logic.** This is the Clean Core promise.

### 2. Event-driven decoupling

When `InvoiceService.create()` finishes, it publishes an `invoice_created`
event. A separate listener:
- Logs an audit entry
- Refreshes DuckDB KPIs
- Sends a notification

The service doesn't know who consumes the event. We can add new
listeners (e.g. SAP Event Mesh publisher) without touching the service.

### 3. PostgreSQL = source of truth, DuckDB = analytical mirror

PostgreSQL is the transactional database. After every relevant write,
listeners mirror critical tables into DuckDB. This mirrors the
HANA row-store + column-store calc-view pattern.

### 4. ABAP-style naming

| ABAP Concept | Python Equivalent |
|---|---|
| Function group `ZFIR` | module `app.services` |
| Function module `BAPI_INVOICE_CREATE` | `InvoiceService.create()` |
| Class `ZCL_INVOICE_SVC` | `class InvoiceService` |
| Number range `NRIV` | `BaseService.next_document_number()` |
| Application log `SLG1` | `app.models.audit.AuditLog` |
| Domain event `SWE_EVENT` | `app.core.events.DomainEvent` |
| OData V4 service | `/odata/*` FastAPI routes |
| CDS view | `app.models.*` + `app.schemas.*` |
| BTP Integration Suite | `app.integration.*` |
| SAP Joule | `app.ai.copilot.CopilotService` |

### 5. Why the AI Copilot has explicit guardrails

The most common failure mode of LLM-driven ERP systems is destructive
SQL injection. Our `SQLGuardrails` enforces:

- **READ-ONLY**: any `INSERT/UPDATE/DELETE/DROP/...` is rejected.
- **Schema-scoped**: only whitelisted ERP tables are queryable.
- **Single statement**: no `;` chains.
- **Comment safety**: blocks `-- ... /*` injection patterns.

## Module structure

```
backend/app/
├── core/          infrastructure (config, db, security, events, logging)
├── api/routes/    HTTP layer (no logic)
├── models/        SQLAlchemy ORM (transparent tables)
├── schemas/       Pydantic DTOs
├── services/      Business logic (ZCL_* simulation)
├── events/        Domain event listeners
├── analytics/     DuckDB + KPIs + ML
├── ai/            Copilot, intent, guardrails, insights
└── integration/   BTP side-by-side adapters
```

## Deployment topology

```
[Browser] → [Vite static / nginx] → [FastAPI / Uvicorn]
                                          │
                                          ├→ PostgreSQL 16
                                          └→ DuckDB file volume
```

For production:
- Replace SQLite-style `init_db()` with Alembic migrations
- Add Redis for event bus + Celery for async listeners
- Wire EventMeshClient to real SAP Enterprise Event Mesh
- Replace RFCMock with PyRFC + SAP JCo
