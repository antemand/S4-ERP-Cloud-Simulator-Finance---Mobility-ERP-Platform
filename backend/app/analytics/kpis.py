"""
KPI service - aggregate metrics over DuckDB.

KPIs computed:
  - Total revenue
  - Monthly Recurring Revenue (MRR) from subscriptions
  - Outstanding receivables
  - Average payment delay
  - Cost center utilization
  - Customer count
  - Active subscription count
  - Vehicle fleet utilization
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Dict, List

from app.analytics.duck import DuckAnalytics

logger = logging.getLogger("erp.analytics.kpis")


class KPIService:
    """Compute executive KPIs from the OLAP warehouse."""

    def __init__(self):
        self.duck = DuckAnalytics()

    def _q(self, sql: str) -> List[Dict]:
        with self.duck as d:
            return d.query(sql)

    # ---------- Headline ----------
    def headline(self) -> Dict:
        try:
            revenue = self._q(
                "SELECT COALESCE(SUM(gross_amount), 0) AS r FROM invoices WHERE status != 'CANCELLED'"
            )
            outstanding = self._q(
                "SELECT COALESCE(SUM(outstanding_amount), 0) AS o FROM invoices WHERE outstanding_amount > 0 AND status != 'CANCELLED'"
            )
            mrr = self._q(
                "SELECT COALESCE(SUM(monthly_rate), 0) AS m FROM subscriptions WHERE status = 'ACTIVE'"
            )
            customers = self._q("SELECT COUNT(*) AS c FROM customers WHERE status='ACTIVE'")
            active_subs = self._q("SELECT COUNT(*) AS c FROM subscriptions WHERE status='ACTIVE'")
            vehicles = self._q("SELECT COUNT(*) AS total, "
                               "SUM(CASE WHEN status='ASSIGNED' THEN 1 ELSE 0 END) AS assigned "
                               "FROM vehicles")
            payments = self._q("SELECT COALESCE(SUM(amount), 0) AS t FROM payments")
            overdue = self._q(
                "SELECT COUNT(*) AS c, COALESCE(SUM(outstanding_amount), 0) AS a "
                "FROM invoices WHERE due_date < CURRENT_DATE AND outstanding_amount > 0 AND status != 'CANCELLED'"
            )
            return {
                "total_revenue": float(revenue[0]["r"]) if revenue else 0.0,
                "outstanding_receivables": float(outstanding[0]["o"]) if outstanding else 0.0,
                "mrr": float(mrr[0]["m"]) if mrr else 0.0,
                "active_customers": int(customers[0]["c"]) if customers else 0,
                "active_subscriptions": int(active_subs[0]["c"]) if active_subs else 0,
                "total_payments": float(payments[0]["t"]) if payments else 0.0,
                "overdue_invoices": int(overdue[0]["c"]) if overdue else 0,
                "overdue_amount": float(overdue[0]["a"]) if overdue else 0.0,
                "vehicles_total": int(vehicles[0]["total"]) if vehicles else 0,
                "vehicles_assigned": int(vehicles[0]["assigned"] or 0) if vehicles else 0,
            }
        except Exception as e:  # noqa: BLE001
            logger.exception("headline KPI failed: %s", e)
            # Fallback: compute from PostgreSQL directly
            return self._headline_fallback()

    def _headline_fallback(self) -> Dict:
        from app.core.database import session_scope
        from app.models.invoice import Invoice
        from app.models.payment import Payment
        from app.models.subscription import Subscription
        from app.models.customer import Customer
        from app.models.vehicle import Vehicle
        from sqlalchemy import func as sqlfunc

        with session_scope() as db:
            rev = db.query(sqlfunc.coalesce(sqlfunc.sum(Invoice.gross_amount), 0)).filter(
                Invoice.status != "CANCELLED"
            ).scalar() or 0
            out = db.query(sqlfunc.coalesce(sqlfunc.sum(Invoice.outstanding_amount), 0)).filter(
                Invoice.outstanding_amount > 0, Invoice.status != "CANCELLED"
            ).scalar() or 0
            mrr = db.query(sqlfunc.coalesce(sqlfunc.sum(Subscription.monthly_rate), 0)).filter(
                Subscription.status == "ACTIVE"
            ).scalar() or 0
            cust = db.query(sqlfunc.count(Customer.id)).filter(Customer.status == "ACTIVE").scalar() or 0
            subs = db.query(sqlfunc.count(Subscription.id)).filter(Subscription.status == "ACTIVE").scalar() or 0
            pays = db.query(sqlfunc.coalesce(sqlfunc.sum(Payment.amount), 0)).scalar() or 0
            od = db.query(
                sqlfunc.count(Invoice.id),
                sqlfunc.coalesce(sqlfunc.sum(Invoice.outstanding_amount), 0),
            ).filter(
                Invoice.due_date < date.today(),
                Invoice.outstanding_amount > 0,
                Invoice.status != "CANCELLED",
            ).first()
            v_total = db.query(sqlfunc.count(Vehicle.id)).scalar() or 0
            v_assigned = db.query(sqlfunc.count(Vehicle.id)).filter(Vehicle.status == "ASSIGNED").scalar() or 0
        return {
            "total_revenue": float(rev),
            "outstanding_receivables": float(out),
            "mrr": float(mrr),
            "active_customers": int(cust),
            "active_subscriptions": int(subs),
            "total_payments": float(pays),
            "overdue_invoices": int(od[0] or 0),
            "overdue_amount": float(od[1] or 0),
            "vehicles_total": int(v_total),
            "vehicles_assigned": int(v_assigned),
        }

    # ---------- Revenue over time ----------
    def revenue_timeseries(self, months: int = 12) -> List[Dict]:
        from app.core.database import session_scope
        from app.models.invoice import Invoice
        from sqlalchemy import func as sqlfunc

        start = date.today() - timedelta(days=months * 30)
        with session_scope() as db:
            rows = db.query(
                sqlfunc.date_trunc("month", Invoice.invoice_date).label("month"),
                sqlfunc.sum(Invoice.gross_amount).label("revenue"),
                sqlfunc.sum(Invoice.net_amount).label("net"),
                sqlfunc.count(Invoice.id).label("count"),
            ).filter(
                Invoice.invoice_date >= start, Invoice.status != "CANCELLED"
            ).group_by("month").order_by("month").all()
        return [
            {"month": r.month.strftime("%Y-%m"), "revenue": float(r.revenue or 0),
             "net": float(r.net or 0), "invoices": int(r.count or 0)}
            for r in rows
        ]

    # ---------- Cost center utilization ----------
    def cost_center_utilization(self) -> List[Dict]:
        from app.core.database import session_scope
        from app.models.cost_center import CostCenter
        from sqlalchemy import func as sqlfunc

        with session_scope() as db:
            rows = db.query(CostCenter).all()
        out = []
        for cc in rows:
            budget = float(cc.annual_budget or 0)
            consumed = float(cc.consumed_budget or 0)
            out.append({
                "code": cc.cost_center_code,
                "name": cc.name,
                "department": cc.department,
                "budget": budget,
                "consumed": consumed,
                "remaining": budget - consumed,
                "utilization_pct": round((consumed / budget * 100) if budget else 0, 2),
                "overspent": consumed > budget,
            })
        return out

    # ---------- Top customers by revenue ----------
    def top_customers(self, limit: int = 10) -> List[Dict]:
        from app.core.database import session_scope
        from app.models.customer import Customer
        from app.models.invoice import Invoice
        from sqlalchemy import func as sqlfunc

        with session_scope() as db:
            rows = db.query(
                Customer.id, Customer.customer_number, Customer.name,
                sqlfunc.coalesce(sqlfunc.sum(Invoice.gross_amount), 0).label("rev"),
                sqlfunc.count(Invoice.id).label("inv_count"),
            ).join(Invoice, Invoice.customer_id == Customer.id).filter(
                Invoice.status != "CANCELLED"
            ).group_by(Customer.id).order_by(sqlfunc.desc("rev")).limit(limit).all()
        return [
            {"customer_id": r.id, "customer_number": r.customer_number, "name": r.name,
             "revenue": float(r.rev), "invoices": int(r.inv_count)}
            for r in rows
        ]
