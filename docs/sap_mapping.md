# SAP S/4HANA Mapping

This document explains how each SAP concept is implemented in the
ERP S/4HANA Cloud Simulator.

## High-level mapping

| SAP Concept               | Project Implementation                                |
|---------------------------|-------------------------------------------------------|
| ABAP Class (ZCL_*_SVC)     | `app/services/*_service.py`                            |
| ABAP Function Module      | Service method                                        |
| CDS View (transparent)    | `app/models/*.py` (SQLAlchemy)                        |
| CDS View (analytical)     | `app/analytics/duck.py` + `app/analytics/kpis.py`     |
| OData V4 service           | `app/api/routes/*.py`                                  |
| Number Range (NRIV)       | `app/services/base.py: BaseService.next_document_number` |
| Application Log (SLG1)     | `app.models.audit.AuditLog` + `app.services.base.write_audit_log` |
| IDoc / Business Event     | `app.core.events.DomainEvent` + `app.core.events.publish` |
| Enterprise Event Mesh      | `app.integration.event_mesh.EventMeshClient`           |
| BTP Integration Suite      | `app.integration.webhook.WebhookAdapter`               |
| RFC (BAPI_*)               | `app.integration.rfc_mock.RFCMock`                     |
| SAP HANA Calc View         | `app.analytics.duck.DuckAnalytics.refresh_all_kpis`    |
| SAP IBP forecast           | `app.analytics.forecast.ForecastService`               |
| SAP Joule / AI Core        | `app.ai.copilot.CopilotService`                        |
| Fiori UI                   | `frontend/src/pages/*`                                 |
| Fiori Launchpad tile       | `frontend/src/components/Layout.tsx` navigation        |
| PFCG authorization         | `app.core.security.Role` + `require_roles(...)`         |

## Transaction codes (TCodes) covered

| TCode       | Description                                | Endpoint                                |
|-------------|--------------------------------------------|-----------------------------------------|
| FB60 / FB70 | Enter vendor / customer invoice            | `POST /odata/invoices` + `POST /invoices/{id}/post` |
| F-28        | Incoming payment (with allocation)         | `POST /odata/payments`                  |
| F-02        | GL document posting                        | `POST /odata/gl-accounts/...` (via listener) |
| FB05        | Clear / match invoices                     | `POST /odata/payments` with allocations |
| XD01 / BP   | Create customer (Business Partner)         | `POST /odata/customers`                 |
| KE5Z / KS01 | Create cost center                         | `POST /odata/cost-centers`              |
| VA01        | Create subscription contract (mobility)    | `POST /odata/subscriptions`             |
| F-32        | Clear customer line items                  | `POST /odata/payments/{id}/match`       |
| ME23N       | Display purchase order (we don't do P2P)   | (out of scope)                          |
| FBL5N       | Customer line item display                 | `GET /odata/gl-accounts/entries?customer_id=` |
| S_ALR_87012178 | Trial balance                            | `GET /odata/gl-accounts/trial-balance`  |
| MB52        | Vehicle master display                     | `GET /odata/vehicles`                   |
| IW39        | Equipment list (vehicle status)            | `GET /odata/vehicles?status=`           |

## Clean Core checklist

✅ **No business logic in the API layer** — `app/api/routes/*` only marshal HTTP.

✅ **Service layer is the single source of truth** — all rules live in
   `app/services/*`.

✅ **Events are decoupled** — services publish, listeners react. Services
   never directly call other services for cross-cutting effects.

✅ **Schema is replaceable** — swap PostgreSQL for HANA Cloud without
   touching the service layer (just update `core/database.py`).

✅ **Integration is an extension** — `app/integration/*` is an
   *outbound* concern, not a service-layer concern.

✅ **Authorization is a cross-cutting concern** — `require_roles(...)`
   is applied at the API boundary; services don't re-check roles.

✅ **PII / audit** — every write produces an `AuditLog` entry and a
   domain event. The `audit_logs` table is append-only.

## What is *not* included (by design)

- Real SAP JCo / PyRFC connectivity (use `RFCMock` as a placeholder)
- Real Enterprise Event Mesh (use `EventMeshClient` as a placeholder)
- ABAP source code generation (we simulate the ABAP semantics in Python)
- ALE / IDoc XML formats (we use the in-process `DomainEvent` envelope)
- SAP GUI / Dynpro screens (we use Fiori-inspired web UI)
- Multi-tenant / multi-client (`MANDT`) — single company code 1000
