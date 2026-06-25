# Domain Model

The ERP S/4HANA Cloud Simulator's data model covers the **Finance**
and **Mobility** domains.

## Entity-Relationship Overview

```
                    ┌──────────────┐
                    │   Customer   │   (KNA1 / BP)
                    └──────┬───────┘
                           │ 1
        ┌──────────────────┼──────────────────┐
        │ N                │ N                │ N
        ▼                  ▼                  ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   Invoice    │    │   Payment    │    │ Subscription │
└──────┬───────┘    └──────┬───────┘    └──────┬───────┘
       │ 1                 │ 1                 │ 1
       │ N                 │ N                 │ N
       ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│ InvoiceItem  │    │PaymentAlloc. │    │ BillingCycle │
└──────────────┘    └──────────────┘    └──────┬───────┘
                                             │ N
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│ CostCenter   │    │    Vehicle   │◄───┤  (linked)   │
└──────┬───────┘    └──────────────┘    └──────────────┘
       │ 1
       │ N
       ▼
┌──────────────────────────────────────────────────────────────────┐
│                    GeneralLedgerEntry                           │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│  AuditLog (append-only)                                         │
└──────────────────────────────────────────────────────────────────┘
```

## Tables in detail

### customers (KNA1)
- `customer_number` (BP role), `name`, `legal_form`, `vat_id`
- `credit_limit`, `payment_terms` (NET14/NET30/NET60)
- `customer_segment` (VIP/STANDARD/FLEET)
- `status` (ACTIVE/BLOCKED/INACTIVE)

### invoices (VBRK)
- `invoice_number` (RV-YYYY-NNNNNNNN) – number range
- `invoice_type` (F2 invoice / RE credit memo)
- `customer_id` → customers
- `cost_center_id` → cost_centers (optional)
- `subscription_id` → subscriptions (optional)
- `net_amount`, `tax_amount`, `gross_amount`
- `paid_amount`, `outstanding_amount`
- `status` (DRAFT/POSTED/PARTIALLY_PAID/PAID/OVERDUE/CANCELLED)
- `payment_status` (OPEN/PARTIAL/CLEARED)

### invoice_items (VBRP)
- `line_number`, `material_number`, `description`
- `quantity`, `unit`, `unit_price`
- `tax_rate`, `tax_amount`
- `gl_account` (revenue account), `cost_center_id`

### payments
- `payment_number` (PAY-YYYY-NNNNNNNN)
- `customer_id` → customers
- `amount`, `currency`, `payment_method`
- `status` (RECEIVED/MATCHED/PARTIALLY_MATCHED/UNMATCHED/REVERSED)

### payment_allocations
Many-to-many bridge: `payment_id` ↔ `invoice_id` with `allocated_amount`
and `clearing_document` (= payment_number, like SAP AUGBL).

### cost_centers (KOSTL)
- `cost_center_code` (CC-YYYY-NNNNNNNN)
- `annual_budget`, `consumed_budget`
- `responsible_person`, `department`
- `hierarchy_level`, `parent_cost_center` (hierarchy support)
- `controlling_area`, `company_code`

### vehicles
- `vin` (unique), `license_plate` (unique)
- `make`, `model`, `model_year`, `segment`, `fuel_type`
- `acquisition_cost`, `current_value`, `monthly_depreciation`
- `odometer_km`, `status` (AVAILABLE/ASSIGNED/MAINTENANCE/RETIRED)
- `home_location`

### subscriptions
- `subscription_number` (SUB-YYYY-NNNNNNNN)
- `customer_id` → customers
- `vehicle_id` → vehicles (assigned)
- `monthly_rate`, `included_km_per_month`, `extra_km_rate`
- `start_date`, `end_date`, `term_months`
- `status` (CREATED/ACTIVE/PAUSED/TERMINATED/EXPIRED)

### billing_cycles
- `subscription_id` → subscriptions
- `cycle_number`, `period_start`, `period_end`
- `base_amount`, `usage_amount` (over-km), `total_amount`
- `km_driven`, `invoice_id` (link to actual invoice)
- `status` (PLANNED/INVOICED/CLOSED)

### general_ledger_entries (BSEG)
- `document_number` (BELNR) – groups lines into a balanced doc
- `gl_account` (HKONT) – SKR04 chart of accounts
- `cost_center_id` → cost_centers
- `customer_id` → customers
- `debit_amount`, `credit_amount`
- `posting_date`, `fiscal_year`, `fiscal_period`
- `reference_document_type` + `reference_document_id`
  (INVOICE / PAYMENT / SUBSCRIPTION)
- `text` (BKTXT), `document_type`, `company_code`

### usage_events
- `vehicle_id` → vehicles
- `event_type` (MILEAGE / FUEL / CHARGING / MAINTENANCE / DAMAGE)
- `km`, `energy_kwh`, `fuel_liters`, `cost_amount`

### audit_logs (append-only)
- `timestamp`, `actor`, `event_type`, `action`
- `aggregate_type`, `aggregate_id`, `description`

## ER Cardinality summary

| Parent        | Child                | Cardinality | On delete      |
|---------------|----------------------|-------------|----------------|
| Customer      | Invoice              | 1:N         | restrict       |
| Customer      | Payment              | 1:N         | restrict       |
| Customer      | Subscription         | 1:N         | restrict       |
| Invoice       | InvoiceItem          | 1:N         | CASCADE        |
| Invoice       | PaymentAllocation    | 1:N         | restrict       |
| Payment       | PaymentAllocation    | 1:N         | CASCADE        |
| Vehicle       | Subscription         | 1:N         | SET NULL       |
| Subscription  | BillingCycle         | 1:N         | CASCADE        |
| Subscription  | Invoice              | 1:N         | SET NULL       |
| CostCenter    | GLEntry              | 1:N         | SET NULL       |
| Customer      | GLEntry              | 1:N         | SET NULL       |
| Invoice       | GLEntry              | 1:1 ref     | SET NULL       |
| Payment       | GLEntry              | 1:1 ref     | SET NULL       |
| Vehicle       | UsageEvent           | 1:N         | CASCADE        |

## Money & Decimal handling

- All monetary values use `numeric(18, 2)` in PostgreSQL = `Decimal` in Python.
- Currency code (ISO-4217) is stored alongside.
- All GL documents must balance (debit = credit) – enforced at
  `GeneralLedgerService.post_document()`.

## Status state machines

### Invoice
```
DRAFT → POSTED → PARTIALLY_PAID → PAID
                ↘ OVERDUE → PAID
                ↘ CANCELLED
```

### Payment
```
RECEIVED → MATCHED
         ↘ PARTIALLY_MATCHED → MATCHED
         ↘ UNMATCHED (rejected)
         ↘ REVERSED
```

### Subscription
```
CREATED → ACTIVE → TERMINATED
                 ↘ EXPIRED
         ↘ PAUSED → ACTIVE
```

### Vehicle
```
AVAILABLE → ASSIGNED → AVAILABLE
          ↘ MAINTENANCE → AVAILABLE
          ↘ RETIRED
```

## Indexes

All foreign keys are indexed. Time-series columns (`created_at`, `invoice_date`,
`posting_date`, `start_date`) are indexed to optimize dashboard queries.
