// TypeScript domain types - mirror backend Pydantic schemas

export type Role = "ADMIN" | "ANALYST" | "VIEWER";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  token_type: string;
  expires_in: number;
  role: Role;
  user_id: number;
  full_name: string;
}

export interface Customer {
  id: number;
  customer_number: string;
  name: string;
  legal_form?: string;
  email?: string;
  city?: string;
  country: string;
  industry?: string;
  credit_limit: number;
  payment_terms: string;
  customer_segment: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface InvoiceItem {
  id: number;
  line_number: number;
  description: string;
  quantity: number;
  unit: string;
  unit_price: number;
  net_amount: number;
  tax_rate: number;
  tax_amount: number;
  gl_account: string;
  cost_center_id?: number;
}

export interface Invoice {
  id: number;
  invoice_number: string;
  invoice_type: string;
  customer_id: number;
  cost_center_id?: number;
  subscription_id?: number;
  invoice_date: string;
  due_date: string;
  posting_date: string;
  net_amount: number;
  tax_amount: number;
  gross_amount: number;
  paid_amount: number;
  outstanding_amount: number;
  currency: string;
  status: string;
  payment_status: string;
  reference?: string;
  notes?: string;
  created_at: string;
  items: InvoiceItem[];
}

export interface Payment {
  id: number;
  payment_number: string;
  customer_id: number;
  payment_date: string;
  amount: number;
  currency: string;
  payment_method: string;
  reference?: string;
  status: string;
  created_at: string;
  allocations: { id: number; invoice_id: number; allocated_amount: number; allocation_date: string }[];
}

export interface CostCenter {
  id: number;
  cost_center_code: string;
  name: string;
  description?: string;
  responsible_person?: string;
  department?: string;
  annual_budget: number;
  consumed_budget: number;
  company_code: string;
  currency: string;
  status: string;
}

export interface Vehicle {
  id: number;
  vin: string;
  license_plate: string;
  make: string;
  model: string;
  model_year: number;
  segment: string;
  fuel_type: string;
  color?: string;
  acquisition_cost: number;
  monthly_depreciation: number;
  current_value: number;
  odometer_km: number;
  status: string;
  home_location?: string;
}

export interface Subscription {
  id: number;
  subscription_number: string;
  customer_id: number;
  vehicle_id?: number;
  plan_type: string;
  monthly_rate: number;
  included_km_per_month: number;
  start_date: string;
  end_date: string;
  term_months: number;
  status: string;
  billing_cycles: BillingCycle[];
}

export interface BillingCycle {
  id: number;
  cycle_number: number;
  period_start: string;
  period_end: string;
  base_amount: number;
  usage_amount: number;
  total_amount: number;
  km_driven: number;
  status: string;
}

export interface GLEntry {
  id: number;
  document_number: string;
  line_number: number;
  posting_date: string;
  document_date: string;
  fiscal_year: number;
  fiscal_period: number;
  gl_account: string;
  cost_center_id?: number;
  customer_id?: number;
  debit_amount: number;
  credit_amount: number;
  currency: string;
  text?: string;
  document_type: string;
  reference_document_type?: string;
  reference_document_id?: number;
}

export interface HeadlineKPI {
  total_revenue: number;
  outstanding_receivables: number;
  mrr: number;
  active_customers: number;
  active_subscriptions: number;
  total_payments: number;
  overdue_invoices: number;
  overdue_amount: number;
  vehicles_total: number;
  vehicles_assigned: number;
}

export interface RevenuePoint {
  month: string;
  revenue: number;
  net: number;
  invoices: number;
}

export interface ForecastPoint {
  month: string;
  yhat: number;
  yhat_lower: number;
  yhat_upper: number;
}

export interface ForecastResult {
  horizon_months: number;
  method: string;
  forecast: ForecastPoint[];
  history: RevenuePoint[];
}

export interface CopilotResponse {
  intent: string;
  question: string;
  sql: string | null;
  sql_explanation?: string;
  guardrails: { ok: boolean; reason: string };
  rows: Record<string, unknown>[];
  row_count: number;
  insight: string;
  method?: string;
  history?: RevenuePoint[];
}

export interface AuditLog {
  id: number;
  timestamp: string;
  actor: string;
  event_type: string;
  action: string;
  aggregate_type?: string;
  aggregate_id?: string;
  description?: string;
}

export interface DomainEvent {
  event_id: string;
  event_type: string;
  occurred_at: string;
  aggregate_type: string;
  aggregate_id?: unknown;
  actor: string;
  payload: Record<string, unknown>;
}
