# API Design (OData V4 style)

All endpoints are mounted under `/odata/*` and follow the SAP
**OData V4** conventions.

## Conventions

- Plural resource names (`/invoices`, `/customers`)
- Filtering via query string (`?status=PAID&search=...`)
- Pagination via `skip` + `limit`
- Plain JSON arrays (OData envelope omitted for simplicity)
- Errors are standard `{"detail": "..."}` from FastAPI
- All write endpoints require JWT Bearer token

## Authentication

| Endpoint                                | Required role  |
|-----------------------------------------|----------------|
| `POST /auth/login` / `POST /auth/token`| none           |
| `GET  /auth/me`                         | any logged-in  |
| `POST /auth/users`                      | ADMIN          |
| `GET  /odata/**` (read)                 | any logged-in  |
| `POST /odata/invoices`                  | ADMIN, ANALYST |
| `POST /odata/invoices/{id}/post`        | ADMIN, ANALYST |
| `POST /odata/invoices/{id}/cancel`      | ADMIN          |
| `POST /odata/payments`                  | ADMIN, ANALYST |
| `POST /odata/subscriptions`             | ADMIN, ANALYST |
| `POST /odata/subscriptions/{id}/terminate` | ADMIN       |
| `GET  /odata/audit/logs`                | ADMIN, ANALYST |

## Endpoint catalog

### Auth (`/auth`)
- `POST /auth/login` → TokenResponse
- `POST /auth/token` (OAuth2 form) → TokenResponse
- `GET /auth/me` → User
- `POST /auth/users` → User **[ADMIN]**

### Customers (`/customers`)
- `GET /customers?search=&status=&segment=&skip=&limit=` → Customer[]
- `GET /customers/{id}` → Customer
- `POST /customers` → Customer **[ADMIN|ANALYST]**
- `PATCH /customers/{id}` → Customer **[ADMIN|ANALYST]**

### Invoices (`/invoices`)
- `GET /invoices?search=&status=&customer_id=&skip=&limit=` → Invoice[]
- `GET /invoices/overdue` → Invoice[]
- `GET /invoices/aged-report` → { total_outstanding, buckets }
- `GET /invoices/{id}` → Invoice (with items)
- `POST /invoices` → Invoice **[ADMIN|ANALYST]**
- `POST /invoices/{id}/post` → Invoice **[ADMIN|ANALYST]**
- `POST /invoices/{id}/cancel?reason=...` → Invoice **[ADMIN]**
- `PATCH /invoices/{id}` → Invoice **[ADMIN|ANALYST]**

### Payments (`/payments`)
- `GET /payments?customer_id=&status=` → Payment[]
- `GET /payments/unmatched` → Payment[]
- `GET /payments/{id}` → Payment
- `POST /payments` → Payment **[ADMIN|ANALYST]**

### Cost Centers (`/cost-centers`)
- `GET /cost-centers?search=&department=&status=` → CostCenter[]
- `GET /cost-centers/{id}` → CostCenter
- `GET /cost-centers/{id}/utilization` → { code, budget, consumed, remaining, utilization_pct }
- `POST /cost-centers` → CostCenter **[ADMIN|ANALYST]**
- `PATCH /cost-centers/{id}` → CostCenter **[ADMIN|ANALYST]**

### Subscriptions (`/subscriptions`)
- `GET /subscriptions?customer_id=&status=` → Subscription[]
- `GET /subscriptions/{id}` → Subscription (with billing_cycles)
- `POST /subscriptions` → Subscription **[ADMIN|ANALYST]**
- `POST /subscriptions/{id}/activate` → Subscription **[ADMIN|ANALYST]**
- `POST /subscriptions/{id}/terminate?reason=...` → Subscription **[ADMIN]**
- `POST /subscriptions/{id}/usage?km=N` → Subscription **[ADMIN|ANALYST]**
- `PATCH /subscriptions/{id}` → Subscription **[ADMIN|ANALYST]**

### Vehicles (`/vehicles`)
- `GET /vehicles?search=&status=&fuel_type=` → Vehicle[]
- `GET /vehicles/{id}` → Vehicle
- `POST /vehicles` → Vehicle **[ADMIN|ANALYST]**
- `PATCH /vehicles/{id}` → Vehicle **[ADMIN|ANALYST]**

### General Ledger (`/gl-accounts`)
- `GET /gl-accounts/entries?gl_account=&customer_id=&from_date=&to_date=` → GLEntry[]
- `GET /gl-accounts/trial-balance` → { gl_account, debit, credit, balance }[]
- `GET /gl-accounts/{gl_account}/balance` → { gl_account, debit, credit, balance }

### Analytics (`/analytics`)
- `GET /analytics/kpis/headline` → HeadlineKPI
- `GET /analytics/kpis/revenue-timeseries?months=12` → RevenuePoint[]
- `GET /analytics/kpis/cost-center-utilization` → CostCenterKPIs[]
- `GET /analytics/kpis/top-customers?limit=10` → CustomerRanking[]
- `GET /analytics/forecast/revenue?horizon_months=6` → ForecastResult
- `GET /analytics/anomalies/invoices?limit=20` → Anomaly[]
- `GET /analytics/anomalies/payments?limit=20` → Anomaly[]

### AI Copilot (`/copilot`)
- `POST /copilot/ask` → CopilotResponse
- `GET /copilot/intents` → { intents: string[] }
- `GET /copilot/schema` → { allowed_tables: string[] }

### Audit (`/audit`)
- `GET /audit/logs?event_type=&actor=&limit=` → AuditLog[] **[ADMIN|ANALYST]**
- `GET /audit/events?limit=` → DomainEvent[]

## Example request / response

### POST /odata/invoices (Create + post + payment)

```http
POST /odata/invoices
Content-Type: application/json
Authorization: Bearer <token>

{
  "customer_id": 1,
  "cost_center_id": 6,
  "invoice_type": "F2",
  "invoice_date": "2024-09-01",
  "due_date": "2024-10-01",
  "posting_date": "2024-09-01",
  "currency": "EUR",
  "items": [
    {
      "line_number": 1,
      "description": "Monthly subscription",
      "quantity": 1,
      "unit": "MON",
      "unit_price": 599.00,
      "tax_rate": 19.00,
      "gl_account": "800000"
    }
  ]
}
```

Response 201:
```json
{
  "id": 42,
  "invoice_number": "RV-2024-0000001",
  "status": "DRAFT",
  "gross_amount": 712.81,
  "outstanding_amount": 712.81,
  "items": [...]
}
```

### POST /odata/invoices/42/post → triggers GL posting

```http
POST /odata/invoices/42/post
Authorization: Bearer <token>
```

Response 200:
```json
{
  "id": 42,
  "invoice_number": "RV-2024-0000001",
  "status": "POSTED"
}
```

Side effects (via event bus):
- `gl_entries` table now has 3 rows (AR debit, Revenue credit, VAT credit)
- `audit_logs` has 2 new rows
- KPI cache refreshed

### POST /odata/copilot/ask

```http
POST /odata/copilot/ask
Content-Type: application/json
Authorization: Bearer <token>

{ "question": "Which cost centers are overspending?" }
```

Response 200:
```json
{
  "intent": "overspend_cost_centers",
  "question": "Which cost centers are overspending?",
  "sql": "SELECT cost_center_code, name, ... FROM cost_centers WHERE consumed_budget > annual_budget",
  "guardrails": { "ok": true, "reason": "ok" },
  "rows": [...],
  "row_count": 2,
  "insight": "🚨 2 cost centers are over budget, with combined overrun of €15,230. ..."
}
```

## Error envelope

```json
{ "detail": "Cannot cancel an invoice with payments" }
```

Status codes:
- `400` – business rule violation
- `401` – missing/invalid token
- `403` – role not authorized
- `404` – entity not found
- `500` – unexpected error
