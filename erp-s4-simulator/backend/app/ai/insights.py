"""
Insight engine - turns raw query results into natural language business explanations.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

logger = logging.getLogger("erp.ai.insights")


class InsightEngine:
    """Convert result rows into business-friendly narrative."""

    def explain(self, intent: str, rows: List[Dict[str, Any]], meta: Dict[str, Any] = None) -> str:
        meta = meta or {}
        try:
            method = getattr(self, f"_explain_{intent}", None)
            if method:
                return method(rows, meta)
            return self._explain_generic(rows, meta)
        except Exception as e:  # noqa: BLE001
            logger.exception("insight failed: %s", e)
            return f"Found {len(rows)} results."

    def _fmt_money(self, v) -> str:
        try:
            return f"€{float(v):,.2f}"
        except (TypeError, ValueError):
            return str(v)

    def _explain_overdue_invoices(self, rows, meta) -> str:
        if not rows:
            return "✅ No invoices are currently overdue. Good cash discipline!"
        total_outstanding = sum(float(r.get("outstanding_amount", 0)) for r in rows)
        top = rows[0]
        return (
            f"⚠️ {len(rows)} invoices are overdue, with a total outstanding of "
            f"{self._fmt_money(total_outstanding)}. The most overdue is "
            f"{top.get('invoice_number')} ({int(top.get('days_overdue', 0))} days late, "
            f"outstanding {self._fmt_money(top.get('outstanding_amount'))}). "
            f"Recommended action: prioritize collections on the top offenders and "
            f"consider dunning letters for >30 day balances."
        )

    def _explain_revenue_trend(self, rows, meta) -> str:
        if not rows:
            return "No revenue data available for the selected period."
        revs = [float(r.get("revenue", 0)) for r in rows]
        first, last = revs[0], revs[-1]
        delta = last - first
        pct = (delta / first * 100) if first else 0
        direction = "up" if delta >= 0 else "down"
        return (
            f"📈 Revenue over the last {len(rows)} months: started at {self._fmt_money(first)} "
            f"and ended at {self._fmt_money(last)} — {direction} {abs(pct):.1f}%. "
            f"Best month: {self._fmt_money(max(revs))}, worst month: {self._fmt_money(min(revs))}."
        )

    def _explain_revenue_drop(self, rows, meta) -> str:
        if not rows:
            return "No recent revenue data available for analysis."
        drops = [r for r in rows if r.get("pct_change") is not None and float(r["pct_change"]) < 0]
        if not drops:
            return "Revenue has not dropped in the last 6 months. 👍"
        worst = min(drops, key=lambda r: float(r["pct_change"]))
        return (
            f"📉 Revenue dropped in {len(drops)} of the last {len(rows)} months. "
            f"Worst drop: {worst['month']} at {float(worst['pct_change']):.1f}% "
            f"(from {self._fmt_money(worst.get('prev', 0))} to {self._fmt_money(worst.get('revenue', 0))}). "
            f"Investigate: customer churn, pricing, seasonality, or invoice posting delays."
        )

    def _explain_top_customers(self, rows, meta) -> str:
        if not rows:
            return "No customer revenue data available."
        top3 = rows[:3]
        names = ", ".join(f"{r.get('name')} ({self._fmt_money(r.get('total_revenue', 0))})" for r in top3)
        total_top = sum(float(r.get("total_revenue", 0)) for r in rows)
        return (
            f"👥 Top {len(rows)} customers contributed {self._fmt_money(total_top)}. "
            f"Leading customers: {names}."
        )

    def _explain_overspend_cost_centers(self, rows, meta) -> str:
        if not rows:
            return "✅ No cost centers are currently over budget. Excellent financial discipline!"
        total_over = sum(float(r.get("overrun", 0)) for r in rows)
        top = rows[0]
        return (
            f"🚨 {len(rows)} cost centers are over budget, with combined overrun of "
            f"{self._fmt_money(total_over)}. "
            f"Biggest overrun: {top.get('name')} ({top.get('cost_center_code')}) — "
            f"overrun {self._fmt_money(top.get('overrun', 0))} "
            f"({top.get('utilization_pct')}% of annual budget). "
            f"Action: budget review meeting with the responsible person."
        )

    def _explain_cost_center_utilization(self, rows, meta) -> str:
        if not rows:
            return "No cost center data available."
        avg = sum(float(r.get("utilization_pct", 0)) for r in rows) / max(1, len(rows))
        return f"📊 Average cost center utilization is {avg:.1f}% across {len(rows)} centers."

    def _explain_outstanding_invoices(self, rows, meta) -> str:
        if not rows:
            return "No outstanding invoices."
        total = sum(float(r.get("outstanding_amount", 0)) for r in rows)
        return f"💰 {len(rows)} invoices are outstanding for a total of {self._fmt_money(total)}."

    def _explain_payment_delay(self, rows, meta) -> str:
        if not rows:
            return "No late payments on record — strong customer payment behaviour! 🎉"
        worst = rows[0]
        return (
            f"⏱️ Worst-paying customer is {worst.get('name')} "
            f"(avg {worst.get('avg_delay_days')} days late). "
            f"Top {len(rows)} customers are late on average by "
            f"{sum(float(r.get('avg_delay_days', 0)) for r in rows)/len(rows):.1f} days. "
            f"Consider credit-limit reviews or stricter payment terms."
        )

    def _explain_subscription_growth(self, rows, meta) -> str:
        if not rows:
            return "No new subscription data available."
        total_new = sum(int(r.get("new_subscriptions", 0)) for r in rows)
        return (
            f"🚗 {total_new} new subscriptions started in the last {len(rows)} months. "
            f"Best month for new sign-ups: {max(rows, key=lambda r: int(r.get('new_subscriptions', 0)))['month']}."
        )

    def _explain_mrr_overview(self, rows, meta) -> str:
        if not rows:
            return "No active subscriptions."
        row = rows[0]
        mrr = float(row.get("mrr", 0))
        arr = float(row.get("arr", 0))
        return (
            f"💸 {int(row.get('active_subscriptions', 0))} active subscriptions. "
            f"MRR: {self._fmt_money(mrr)} · ARR: {self._fmt_money(arr)} · "
            f"Avg rate: {self._fmt_money(row.get('avg_rate', 0))}/month."
        )

    def _explain_forecast(self, rows, meta) -> str:
        f = meta.get("forecast") or []
        if not f:
            return "Insufficient data to produce a forecast."
        avg = sum(float(x["yhat"]) for x in f) / len(f)
        return (
            f"🔮 Forecast for next {len(f)} months (method: {meta.get('method','?')}): "
            f"average projected revenue {self._fmt_money(avg)}/month. "
            f"Best month: {self._fmt_money(max(float(x['yhat']) for x in f))}, "
            f"worst case: {self._fmt_money(min(float(x['yhat_lower']) for x in f))}."
        )

    def _explain_vehicle_utilization(self, rows, meta) -> str:
        if not rows:
            return "No vehicles in the fleet."
        return f"🚙 Fleet status: " + ", ".join(f"{r.get('status')}={r.get('count')}" for r in rows)

    def _explain_gl_balance(self, rows, meta) -> str:
        if not rows:
            return "No balance for this GL account."
        r = rows[0]
        return (
            f"📒 GL account balance: debit {self._fmt_money(r.get('debit', 0))} / "
            f"credit {self._fmt_money(r.get('credit', 0))} → "
            f"**balance {self._fmt_money(r.get('balance', 0))}** across {r.get('line_count', 0)} lines."
        )

    def _explain_trial_balance(self, rows, meta) -> str:
        if not rows:
            return "No GL postings yet — trial balance is empty."
        d = sum(float(r.get("debit", 0)) for r in rows)
        c = sum(float(r.get("credit", 0)) for r in rows)
        diff = d - c
        verdict = "balanced ✅" if abs(diff) < 0.01 else f"UNBALANCED by {self._fmt_money(diff)} ❌"
        return f"📊 Trial balance: {verdict} | Total debit {self._fmt_money(d)} / credit {self._fmt_money(c)} across {len(rows)} accounts."

    def _explain_anomalies(self, rows, meta) -> str:
        if not rows:
            return "No anomalies detected in the recent invoice/payment activity."
        return f"🔍 {len(rows)} anomalies detected. Most anomalous: {rows[0]}."

    def _explain_generic(self, rows, meta) -> str:
        if not rows:
            return "No results."
        return f"Found {len(rows)} matching records. First entry: {rows[0]}"
