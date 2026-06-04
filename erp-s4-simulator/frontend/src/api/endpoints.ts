import client from "./client";
import type {
  AuditLog,
  AuthTokens,
  CopilotResponse,
  CostCenter,
  Customer,
  DomainEvent,
  ForecastResult,
  GLEntry,
  HeadlineKPI,
  Invoice,
  Payment,
  RevenuePoint,
  Role,
  Subscription,
  User,
  Vehicle,
} from "@/types";

// ---- Auth ----
export const authApi = {
  login: (email: string, password: string) =>
    client.post<AuthTokens>("/auth/login", { email, password }).then((r) => r.data),
  me: () => client.get<User>("/auth/me").then((r) => r.data),
};

// ---- Customers ----
export const customerApi = {
  list: (params?: Record<string, unknown>) =>
    client.get<Customer[]>("/customers", { params }).then((r) => r.data),
  get: (id: number) => client.get<Customer>(`/customers/${id}`).then((r) => r.data),
  create: (data: Partial<Customer>) =>
    client.post<Customer>("/customers", data).then((r) => r.data),
};

// ---- Invoices ----
export const invoiceApi = {
  list: (params?: Record<string, unknown>) =>
    client.get<Invoice[]>("/invoices", { params }).then((r) => r.data),
  get: (id: number) => client.get<Invoice>(`/invoices/${id}`).then((r) => r.data),
  create: (data: Partial<Invoice>) =>
    client.post<Invoice>("/invoices", data).then((r) => r.data),
  post: (id: number) => client.post<Invoice>(`/invoices/${id}/post`).then((r) => r.data),
  cancel: (id: number, reason: string) =>
    client.post<Invoice>(`/invoices/${id}/cancel`, null, { params: { reason } }).then((r) => r.data),
  overdue: () => client.get<Invoice[]>("/invoices/overdue").then((r) => r.data),
  aged: () => client.get<{ total_outstanding: number; buckets: Record<string, number> }>("/invoices/aged-report").then((r) => r.data),
};

// ---- Payments ----
export const paymentApi = {
  list: (params?: Record<string, unknown>) =>
    client.get<Payment[]>("/payments", { params }).then((r) => r.data),
  get: (id: number) => client.get<Payment>(`/payments/${id}`).then((r) => r.data),
  create: (data: Partial<Payment>) =>
    client.post<Payment>("/payments", data).then((r) => r.data),
  unmatched: () => client.get<Payment[]>("/payments/unmatched").then((r) => r.data),
};

// ---- Cost Centers ----
export const costCenterApi = {
  list: (params?: Record<string, unknown>) =>
    client.get<CostCenter[]>("/cost-centers", { params }).then((r) => r.data),
  get: (id: number) => client.get<CostCenter>(`/cost-centers/${id}`).then((r) => r.data),
  utilization: (id: number) =>
    client
      .get<{ code: string; budget: number; consumed: number; utilization_pct: number }>(
        `/cost-centers/${id}/utilization`
      )
      .then((r) => r.data),
  create: (data: Partial<CostCenter>) =>
    client.post<CostCenter>("/cost-centers", data).then((r) => r.data),
};

// ---- Vehicles ----
export const vehicleApi = {
  list: (params?: Record<string, unknown>) =>
    client.get<Vehicle[]>("/vehicles", { params }).then((r) => r.data),
  get: (id: number) => client.get<Vehicle>(`/vehicles/${id}`).then((r) => r.data),
  create: (data: Partial<Vehicle>) =>
    client.post<Vehicle>("/vehicles", data).then((r) => r.data),
};

// ---- Subscriptions ----
export const subscriptionApi = {
  list: (params?: Record<string, unknown>) =>
    client.get<Subscription[]>("/subscriptions", { params }).then((r) => r.data),
  get: (id: number) => client.get<Subscription>(`/subscriptions/${id}`).then((r) => r.data),
  create: (data: Partial<Subscription>) =>
    client.post<Subscription>("/subscriptions", data).then((r) => r.data),
  activate: (id: number) =>
    client.post<Subscription>(`/subscriptions/${id}/activate`).then((r) => r.data),
  terminate: (id: number, reason: string) =>
    client
      .post<Subscription>(`/subscriptions/${id}/terminate`, null, { params: { reason } })
      .then((r) => r.data),
  usage: (id: number, km: number) =>
    client
      .post<Subscription>(`/subscriptions/${id}/usage`, null, { params: { km } })
      .then((r) => r.data),
};

// ---- GL ----
export const glApi = {
  entries: (params?: Record<string, unknown>) =>
    client.get<GLEntry[]>("/gl-accounts/entries", { params }).then((r) => r.data),
  trialBalance: () => client.get<{ gl_account: string; debit: number; credit: number; balance: number }[]>("/gl-accounts/trial-balance").then((r) => r.data),
  accountBalance: (account: string) =>
    client.get<{ gl_account: string; debit: number; credit: number; balance: number }>(
      `/gl-accounts/${account}/balance`
    ).then((r) => r.data),
};

// ---- Analytics ----
export const analyticsApi = {
  headline: () => client.get<HeadlineKPI>("/analytics/kpis/headline").then((r) => r.data),
  revenueTimeseries: (months = 12) =>
    client.get<RevenuePoint[]>("/analytics/kpis/revenue-timeseries", { params: { months } }).then((r) => r.data),
  costCenterUtilization: () =>
    client
      .get<
        {
          code: string;
          name: string;
          budget: number;
          consumed: number;
          utilization_pct: number;
          overspent: boolean;
        }[]
      >("/analytics/kpis/cost-center-utilization")
      .then((r) => r.data),
  topCustomers: (limit = 10) =>
    client
      .get<{ customer_id: number; name: string; revenue: number; invoices: number }[]>(
        "/analytics/kpis/top-customers",
        { params: { limit } }
      )
      .then((r) => r.data),
  forecast: (horizon = 6) =>
    client.get<ForecastResult>("/analytics/forecast/revenue", { params: { horizon_months: horizon } }).then((r) => r.data),
  invoiceAnomalies: (limit = 20) =>
    client
      .get<
        {
          invoice_id: number;
          invoice_number: string;
          gross_amount: number;
          anomaly_score: number;
          reason: string;
        }[]
      >("/analytics/anomalies/invoices", { params: { limit } })
      .then((r) => r.data),
};

// ---- Copilot ----
export const copilotApi = {
  ask: (question: string) =>
    client.post<CopilotResponse>("/copilot/ask", { question }).then((r) => r.data),
  intents: () => client.get<{ intents: string[] }>("/copilot/intents").then((r) => r.data),
  schema: () =>
    client
      .get<{ allowed_tables: string[] }>("/copilot/schema")
      .then((r) => r.data),
};

// ---- Audit ----
export const auditApi = {
  logs: (params?: Record<string, unknown>) =>
    client.get<AuditLog[]>("/audit/logs", { params }).then((r) => r.data),
  events: (limit = 100) =>
    client.get<DomainEvent[]>("/audit/events", { params: { limit } }).then((r) => r.data),
};

// ---- Helper ----
export const role = (r: Role) => r;
