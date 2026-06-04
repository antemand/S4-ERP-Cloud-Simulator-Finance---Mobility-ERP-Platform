# S4-ERP Cloud Simulator — Finance & Mobility ERP Platform

A full-stack enterprise ERP system inspired by **SAP S/4HANA Cloud**, built with modern technologies while simulating enterprise SAP architecture principles.

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                   React Frontend                     │
│              (Vite + TypeScript + Tailwind)           │
├─────────────────────────────────────────────────────┤
│                   FastAPI REST Layer                  │
│              (OData-style API Endpoints)              │
├─────────────────────────────────────────────────────┤
│                Service Layer (ABAP Sim)               │
│  Invoice │ Payment │ Customer │ GL │ Subscription     │
├─────────────────────────────────────────────────────┤
│                  Event Bus System                     │
│         invoice_created │ payment_received │ ...       │
├─────────────────────────────────────────────────────┤
│     Data Layer          │   Analytics Layer           │
│    PostgreSQL (ERP)     │   DuckDB (KPIs/ML)          │
├─────────────────────────────────────────────────────┤
│              AI Copilot (NL → SQL → Insights)         │
└─────────────────────────────────────────────────────┘
```

## Key Features

- **Clean Core Architecture** — Strict separation of API / Service / Data layers
- **Finance Module** — Invoices, Payments, GL Entries, Cost Centers
- **Mobility Module** — Vehicle Subscriptions (FINN-inspired), Billing Cycles
- **Event-Driven** — Decoupled domain events for audit trails and analytics
- **AI Copilot** — Natural language to safe SQL with business explanation
- **Analytics** — DuckDB-powered KPIs, forecasting (Prophet), anomaly detection
- **Enterprise UI** — Professional dashboard with real-time KPI tiles

## Tech Stack

| Component        | Technology                           |
|------------------|--------------------------------------|
| Backend          | Python 3.12 + FastAPI                |
| API Style        | OData-inspired REST                  |
| Database         | PostgreSQL 16 (transactional)        |
| Analytics        | DuckDB + Prophet + Scikit-learn      |
| AI               | LangChain + OpenAI / Local LLM       |
| Frontend         | React 18 + TypeScript + Vite         |
| UI Framework     | Tailwind CSS + Tremor (dashboard)    |
| Authentication   | JWT (Admin, Analyst, Viewer roles)   |
| Containerization | Docker + Docker Compose              |
| Events           | In-process event bus                 |

## System Architecture (SAP Mapping)

| SAP Concept              | Simulation Component            |
|--------------------------|----------------------------------|
| ABAP Service Layer       | `backend/app/services/`          |
| OData Gateway            | `backend/app/api/routes/`        |
| CDS Views                | `backend/app/analytics/`         |
| BTP Event Mesh           | `backend/app/events/`            |
| SAP Fiori                | React Frontend                   |
| HANA DB                  | PostgreSQL + DuckDB              |
| Clean Core               | Strict layering enforcement      |
| Side-by-Side Extensions  | `backend/app/integration/`       |

## Getting Started

### Prerequisites

- Docker Desktop (Windows)
- Python 3.12+
- Node.js 20+

### Quick Start (Docker)

```bash
docker-compose up --build
```

### Local Development

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

### Seed Data

```bash
python scripts/seed_data.py
```

## API Endpoints

| Method | Endpoint                          | Description              |
|--------|-----------------------------------|--------------------------|
| GET    | /odata/invoices                   | List invoices            |
| POST   | /odata/invoices                   | Create invoice           |
| GET    | /odata/invoices/{id}              | Get invoice details      |
| GET    | /odata/payments                   | List payments            |
| POST   | /odata/payments                   | Record payment           |
| GET    | /odata/customers                  | List customers           |
| GET    | /odata/cost-centers               | List cost centers        |
| GET    | /odata/subscriptions              | List subscriptions       |
| POST   | /odata/subscriptions              | Create subscription      |
| GET    | /odata/vehicles                   | List vehicles            |
| GET    | /odata/general-ledger             | List GL entries          |
| GET    | /odata/analytics/kpis             | Get KPI dashboard        |
| GET    | /odata/analytics/forecast         | Revenue forecast         |
| POST   | /odata/copilot/query              | AI Copilot query         |
| GET    | /odata/audit-logs                 | Audit trail              |

## Domain Model

### Finance
- **Customer** — ERP business partner with credit info
- **Invoice** — Header + line items, tax, status tracking
- **Payment** — Payment records with invoice matching
- **CostCenter** — Budget tracking and allocation
- **GeneralLedger** — Double-entry accounting entries

### Mobility (FINN-inspired)
- **Vehicle** — Vehicle fleet with status and pricing
- **Subscription** — Vehicle leasing with billing cycles
- **BillingCycle** — Monthly/quarterly billing periods
- **UsageEvent** — Mileage tracking and usage-based charges

## AI Copilot

The ERP AI Copilot converts natural language into safe SQL queries:

- **Intent Classification** — Understands ERP-specific queries
- **SQL Generation** — Generates schema-restricted SQL
- **Security Guardrails** — READ-ONLY enforcement, schema whitelist
- **Insight Generation** — Business language explanations

### Example Queries
- "Why did revenue drop last month?"
- "Show overdue invoices with customer names"
- "Which cost centers are overspending?"
- "What is the MRR forecast for next quarter?"
- "Show me subscription growth trend"