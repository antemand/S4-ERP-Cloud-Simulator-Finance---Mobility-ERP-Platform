"""
SQL generator - converts intent + entities into safe SQL.

Uses a template-based approach (deterministic) by default. Optionally
delegates to OpenAI for natural language → SQL when COPILOT_LLM_MODE=openai.
"""
from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional, Tuple

from app.ai.intent import Intent

logger = logging.getLogger("erp.ai.sql")


# Schema allowed to be queried (whitelist - Clean Core principle)
ALLOWED_TABLES = {
    "customers", "invoices", "invoice_items", "payments", "payment_allocations",
    "cost_centers", "subscriptions", "billing_cycles", "vehicles", "usage_events",
    "gl_entries", "audit_logs",
}


class SQLGenerator:
    """Generates safe SQL from a classified intent."""

    def generate(self, intent: Intent, question: str) -> Tuple[str, str]:
        """Returns (sql, explanation)."""
        gen = getattr(self, f"_gen_{intent.value}", None)
        if gen is None:
            return self._gen_unknown(question)
        return gen(question)

    def _wrap(self, sql: str, limit: int = 100) -> str:
        return sql.rstrip(";") + f" LIMIT {limit};"

    def _extract_months(self, q: str) -> Optional[int]:
        m = re.search(r"(\d+)\s*(month|months)", q.lower())
        if m:
            return int(m.group(1))
        m = re.search(r"(\d+)\s*year", q.lower())
        if m:
            return int(m.group(1)) * 12
        return None

    def _extract_limit(self, q: str) -> Optional[int]:
        m = re.search(r"\btop\s+(\d+)\b", q.lower())
        if m:
            return int(m.group(1))
        return None

    # ---- generators ----

    def _gen_overdue_invoices(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT invoice_number, customer_id, gross_amount, outstanding_amount,
                   invoice_date, due_date, status,
                   (CURRENT_DATE - due_date) AS days_overdue
            FROM invoices
            WHERE due_date < CURRENT_DATE
              AND outstanding_amount > 0
              AND status != 'CANCELLED'
            ORDER BY days_overdue DESC
        """)
        return sql, "Listing invoices past their due date with outstanding amounts."

    def _gen_revenue_trend(self, q: str) -> Tuple[str, str]:
        months = self._extract_months(q) or 12
        sql = self._wrap(f"""
            SELECT TO_CHAR(DATE_TRUNC('month', invoice_date), 'YYYY-MM') AS month,
                   SUM(gross_amount) AS revenue,
                   SUM(net_amount) AS net,
                   COUNT(*) AS invoices
            FROM invoices
            WHERE invoice_date >= CURRENT_DATE - INTERVAL '{months} months'
              AND status != 'CANCELLED'
            GROUP BY 1
            ORDER BY 1
        """, limit=50)
        return sql, f"Monthly revenue trend over the last {months} months."

    def _gen_revenue_drop(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            WITH monthly AS (
                SELECT TO_CHAR(DATE_TRUNC('month', invoice_date), 'YYYY-MM') AS month,
                       SUM(gross_amount) AS revenue
                FROM invoices
                WHERE invoice_date >= CURRENT_DATE - INTERVAL '6 months'
                  AND status != 'CANCELLED'
                GROUP BY 1
            )
            SELECT month, revenue,
                   LAG(revenue) OVER (ORDER BY month) AS prev,
                   ROUND(100 * (revenue - LAG(revenue) OVER (ORDER BY month))
                         / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 2) AS pct_change
            FROM monthly
            ORDER BY month
        """, limit=12)
        return sql, "Month-over-month revenue change for the last 6 months."

    def _gen_top_customers(self, q: str) -> Tuple[str, str]:
        limit = self._extract_limit(q) or 10
        sql = self._wrap(f"""
            SELECT c.id, c.customer_number, c.name, c.customer_segment,
                   COUNT(i.id) AS invoice_count,
                   COALESCE(SUM(i.gross_amount), 0) AS total_revenue,
                   COALESCE(SUM(i.outstanding_amount), 0) AS outstanding
            FROM customers c
            LEFT JOIN invoices i ON i.customer_id = c.id AND i.status != 'CANCELLED'
            GROUP BY c.id
            ORDER BY total_revenue DESC
        """, limit=limit)
        return sql, f"Top {limit} customers by total revenue."

    def _gen_overspend_cost_centers(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT cost_center_code, name, department,
                   annual_budget, consumed_budget,
                   ROUND(100 * consumed_budget / NULLIF(annual_budget, 0), 2) AS utilization_pct,
                   (consumed_budget - annual_budget) AS overrun
            FROM cost_centers
            WHERE consumed_budget > annual_budget
            ORDER BY overrun DESC
        """)
        return sql, "Cost centers currently over their annual budget."

    def _gen_cost_center_utilization(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT cost_center_code, name, department,
                   annual_budget, consumed_budget,
                   ROUND(100 * consumed_budget / NULLIF(annual_budget, 0), 2) AS utilization_pct
            FROM cost_centers
            ORDER BY utilization_pct DESC
        """, limit=50)
        return sql, "Cost center budget consumption ranked by utilization."

    def _gen_outstanding_invoices(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT invoice_number, customer_id, gross_amount, outstanding_amount,
                   due_date, status
            FROM invoices
            WHERE outstanding_amount > 0 AND status != 'CANCELLED'
            ORDER BY due_date ASC
        """, limit=200)
        return sql, "All invoices with outstanding amounts."

    def _gen_payment_delay(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT c.id, c.customer_number, c.name,
                   COUNT(p.id) AS payments,
                   ROUND(AVG(p.payment_date - i.due_date), 1) AS avg_delay_days
            FROM payments p
            JOIN payment_allocations pa ON pa.payment_id = p.id
            JOIN invoices i ON i.id = pa.invoice_id
            JOIN customers c ON c.id = p.customer_id
            WHERE p.payment_date > i.due_date
            GROUP BY c.id
            ORDER BY avg_delay_days DESC
        """, limit=20)
        return sql, "Customers ranked by average days late on payments."

    def _gen_subscription_growth(self, q: str) -> Tuple[str, str]:
        months = self._extract_months(q) or 12
        sql = self._wrap(f"""
            SELECT TO_CHAR(DATE_TRUNC('month', start_date), 'YYYY-MM') AS month,
                   COUNT(*) AS new_subscriptions,
                   SUM(monthly_rate) AS new_mrr
            FROM subscriptions
            WHERE start_date >= CURRENT_DATE - INTERVAL '{months} months'
            GROUP BY 1
            ORDER BY 1
        """, limit=24)
        return sql, f"New subscription count and MRR per month for the last {months} months."

    def _gen_mrr_overview(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT
                COUNT(*) AS active_subscriptions,
                SUM(monthly_rate) AS mrr,
                SUM(monthly_rate) * 12 AS arr,
                AVG(monthly_rate) AS avg_rate
            FROM subscriptions
            WHERE status = 'ACTIVE'
        """)
        return sql, "Active subscription counts and MRR/ARR."

    def _gen_forecast(self, q: str) -> Tuple[str, str]:
        return ("__USE_FORECAST_SERVICE__", "Routes to the dedicated forecast service (Prophet/linear).")

    def _gen_vehicle_utilization(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT status, COUNT(*) AS count
            FROM vehicles
            GROUP BY status
            ORDER BY count DESC
        """)
        return sql, "Fleet vehicle counts grouped by status."

    def _gen_gl_balance(self, q: str) -> Tuple[str, str]:
        m = re.search(r"\b(\d{6})\b", q)
        if m:
            acct = m.group(1)
            sql = self._wrap(f"""
                SELECT
                    SUM(debit_amount) AS debit,
                    SUM(credit_amount) AS credit,
                    SUM(debit_amount) - SUM(credit_amount) AS balance,
                    COUNT(*) AS line_count
                FROM gl_entries
                WHERE gl_account = '{acct}'
            """, limit=10)
            return sql, f"Balance for GL account {acct}."
        return self._gen_trial_balance(q)

    def _gen_trial_balance(self, q: str) -> Tuple[str, str]:
        sql = self._wrap("""
            SELECT gl_account,
                   SUM(debit_amount) AS debit,
                   SUM(credit_amount) AS credit,
                   SUM(debit_amount) - SUM(credit_amount) AS balance
            FROM gl_entries
            GROUP BY gl_account
            ORDER BY gl_account
        """, limit=200)
        return sql, "Trial balance across all GL accounts."

    def _gen_anomalies(self, q: str) -> Tuple[str, str]:
        return ("__USE_ANOMALY_SERVICE__", "Routes to the Isolation Forest anomaly service.")

    def _gen_unknown(self, q: str) -> Tuple[str, str]:
        return (
            "SELECT 'Sorry, I could not understand the question' AS message;",
            "No matching intent - returning a placeholder message.",
        )
