# Tests

## Backend

Run from the repository root:

```bash
cd backend
pip install -r requirements.txt
pytest ../tests/backend
```

The unit tests (in `test_services.py`) don't need a database. They cover:
- Password hashing & JWT
- SQL guardrails (READ-ONLY enforcement, schema scoping)
- Intent classifier
- Insight engine
- Document number range

The API smoke tests (in `test_api.py`) require the backend to be running.
They auto-skip if `http://localhost:8000` is not reachable.

## Frontend

The frontend tests are minimal TypeScript/Vitest smoke tests. To enable:

```bash
cd frontend
npm install --save-dev vitest @vitest/ui @testing-library/react @testing-library/jest-dom jsdom
```

Then add to `package.json`:
```json
"scripts": { "test": "vitest" }
```

Run with `npm test`.

## End-to-end (manual)

A full demo flow:

1. `docker compose up --build` (or `bash scripts/run_local.sh`)
2. Open http://localhost:3000
3. Login as `admin@erp.local` / `Admin123!`
4. Visit the dashboard - you should see 6 months of subscription revenue
5. Go to "Invoices" and click "Post" on a DRAFT invoice
6. Verify that a GL entry was created (visit "General Ledger")
7. Go to "AI Copilot" and ask "What is the trial balance?"
8. Verify a balanced trial balance
9. Go to "Audit & Events" to see the event stream

## What is NOT covered

- Multi-tenant / MANDT segregation
- Concurrency / race conditions on payment allocation
- Real JCo / RFC integration
- Performance / load testing
- Real Enterprise Event Mesh semantics
