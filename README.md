# ERP S/4HANA Cloud Simulator — Finance & Mobility Platform

An enterprise-grade, full-stack ERP simulator inspired by **SAP S/4HANA Cloud**, designed for **finance and mobility operations** (invoicing, payments, subscriptions, vehicle leasing, GL posting, analytics, AI copilot).

The system follows the **SAP Clean Core** principles: strict layering, ABAP-style service classes (simulated in Python), OData-style REST APIs, event-driven integration, and BTP side-by-side extension mindset.

---

## ✨ Capabilities

| Domain | Features |
|---|---|
| **Finance** | Customers, Invoices (header+items), Payments, Cost Centers, General Ledger (double-entry) |
| **Mobility** | Vehicles, Subscriptions (vehicle leasing), Billing cycles, Usage events |
| **Analytics** | KPI aggregation in DuckDB, Revenue forecasting (Prophet), Anomaly detection (Isolation Forest) |
| **AI Copilot** | Natural language → SQL, schema-scoped, read-only guardrails, business insight generation |
| **Integration** | Event bus (in-process + webhook out), RFC mock, file drop simulation |
| **Security** | JWT (HS256), roles (Admin / Analyst / Viewer), bcrypt password hashing, audit log |

---

## 🏗️ Architecture (Clean Core)

```
[React + TS Frontend]
        │   REST/OData
        ▼
[FastAPI API Layer]  ── only HTTP marshaling
        │
        ▼
[Service Layer]      ── ALL business logic (ABAP-style ZCL_* classes)
        │
        ├──► [Event Bus]  ──► GL Posting, KPI Refresh, Audit, Notifications
        │
        ▼
[Data Layer]   PostgreSQL (OLTP) + DuckDB (OLAP)
[AI / ML]      Intent → NL-SQL → Guardrails → Insights
[Integration]  Webhook out, File drop in, Event Mesh
```

See [`docs/architecture.md`](docs/architecture.md) and the text diagram in [`ARCHITECTURE.txt`](ARCHITECTURE.txt).

---

## 🗂️ Repository Structure

```
erp-s4-simulator/
├── README.md
├── docker-compose.yml
├── .env.example
├── .gitignore
├── ARCHITECTURE.txt
│
├── backend/                    FastAPI app
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py             FastAPI entrypoint
│       ├── core/               config, db, security, event bus
│       ├── api/routes/         OData-style endpoints
│       ├── models/             SQLAlchemy ORM
│       ├── schemas/            Pydantic DTOs
│       ├── services/           Business logic (Invoice, Payment, …)
│       ├── events/             Domain event system + listeners
│       ├── ai/                 Copilot (NL→SQL, insights)
│       ├── analytics/          DuckDB KPI / forecasting / anomaly
│       └── integration/        SAP BTP-style adapters
│
├── frontend/                   React + Vite + TypeScript
│   ├── Dockerfile
│   ├── package.json
│   └── src/
│       ├── api/                Typed API clients
│       ├── pages/              Dashboard, Invoices, Payments, …
│       ├── components/         Reusable UI
│       ├── hooks/
│       ├── store/              Zustand state
│       └── types/
│
├── infra/
│   ├── docker/                 Dockerfiles & nginx
│   └── db/                     init SQL
│
├── scripts/                    seed_data.py, run_local.sh
├── docs/                       architecture, sap_mapping, domain_model, event_system, api_design
└── tests/                      backend & frontend test scaffolding
```

---

## 🚀 Quick Start (Docker)

```bash
git clone <repo>
cd erp-s4-simulator
cp .env.example .env

docker compose up --build
```

Services:

| Port | Service |
|------|---------|
| 3000 | React Frontend (Vite) |
| 8000 | FastAPI Backend |
| 5432 | PostgreSQL |
| 8501 | (optional) Streamlit alternative dashboard |

Default users (created by `seed_data.py`):

| Email | Password | Role |
|---|---|---|
| admin@erp.local | Admin123! | ADMIN |
| analyst@erp.local | Analyst123! | ANALYST |
| viewer@erp.local | Viewer123! | VIEWER |

---

## 🧪 Local Dev (no Docker)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

---

## 🧠 SAP S/4HANA Mapping

| SAP Concept | This Project |
|---|---|
| ABAP Class `ZCL_*_SVC` | `app/services/*_service.py` |
| CDS View | `app/models/*.py` + `app/schemas/*.py` |
| OData V4 API | `/odata/*` routes |
| Application Log (SLG1) | `audit_logs` table |
| IDoc / Business Events | `app/events/event_bus.py` |
| BTP Side-by-Side | `app/integration/` |
| Analytical Engine (HANA calc views) | DuckDB KPI + Prophet |
| SAP Joule (AI) | `app/ai/copilot.py` |

---

## 📚 Documentation

- [docs/architecture.md](docs/architecture.md)
- [docs/sap_mapping.md](docs/sap_mapping.md)
- [docs/domain_model.md](docs/domain_model.md)
- [docs/event_system.md](docs/event_system.md)
- [docs/api_design.md](docs/api_design.md)

---

## 🧾 License

MIT — Educational simulation. Not affiliated with SAP SE.
