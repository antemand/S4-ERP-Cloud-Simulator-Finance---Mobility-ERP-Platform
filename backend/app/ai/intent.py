"""
Intent classifier - maps natural language to an ERP query intent.

Two strategies:
  1. Rule-based (keyword matching) - works offline
  2. Embedding similarity (sentence-transformers) - optional, more robust
"""
from __future__ import annotations

import logging
import re
from enum import Enum
from typing import List, Optional

logger = logging.getLogger("erp.ai.intent")


class Intent(str, Enum):
    OVERDUE_INVOICES = "overdue_invoices"
    REVENUE_DROP = "revenue_drop"
    REVENUE_TREND = "revenue_trend"
    TOP_CUSTOMERS = "top_customers"
    OVERSPEND_COST_CENTERS = "overspend_cost_centers"
    COST_CENTER_UTILIZATION = "cost_center_utilization"
    OUTSTANDING_INVOICES = "outstanding_invoices"
    PAYMENT_DELAY = "payment_delay"
    SUBSCRIPTION_GROWTH = "subscription_growth"
    MRR_OVERVIEW = "mrr_overview"
    FORECAST = "forecast"
    VEHICLE_UTILIZATION = "vehicle_utilization"
    GL_BALANCE = "gl_balance"
    TRIAL_BALANCE = "trial_balance"
    ANOMALIES = "anomalies"
    UNKNOWN = "unknown"


# Intent -> keywords
_RULES: dict[Intent, list[str]] = {
    Intent.OVERDUE_INVOICES: ["overdue", "past due", "late invoices", "unpaid", "delinquent"],
    Intent.REVENUE_DROP: ["revenue drop", "revenue down", "sales decline", "lost revenue", "why did revenue drop"],
    Intent.REVENUE_TREND: ["revenue trend", "revenue over time", "monthly revenue", "revenue chart"],
    Intent.TOP_CUSTOMERS: ["top customer", "best customer", "largest customer", "customer ranking"],
    Intent.OVERSPEND_COST_CENTERS: ["overspend", "over budget", "overrun", "budget exceeded"],
    Intent.COST_CENTER_UTILIZATION: ["cost center", "budget utilization", "spending", "budget consumption"],
    Intent.OUTSTANDING_INVOICES: ["outstanding", "open invoice", "unpaid invoice", "receivable"],
    Intent.PAYMENT_DELAY: ["payment delay", "dso", "days sales outstanding", "average delay"],
    Intent.SUBSCRIPTION_GROWTH: ["subscription growth", "new subscription", "subscriber", "vehicle subscription"],
    Intent.MRR_OVERVIEW: ["mrr", "monthly recurring", "recurring revenue"],
    Intent.FORECAST: ["forecast", "predict", "projection", "next quarter", "next month", "what is the forecast"],
    Intent.VEHICLE_UTILIZATION: ["vehicle utilization", "fleet", "vehicle usage", "vehicle assignment"],
    Intent.GL_BALANCE: ["gl balance", "account balance", "ledger balance"],
    Intent.TRIAL_BALANCE: ["trial balance", "chart of accounts balance"],
    Intent.ANOMALIES: ["anomaly", "anomalies", "unusual", "fraud", "suspicious"],
}


class IntentClassifier:
    """Rule-based intent classifier with optional embedding similarity boost."""

    def classify(self, text: str) -> Intent:
        t = text.lower().strip()
        best: tuple[Intent, int] = (Intent.UNKNOWN, 0)
        for intent, kws in _RULES.items():
            for kw in kws:
                if kw in t:
                    # match score = length of matched keyword
                    if len(kw) > best[1]:
                        best = (intent, len(kw))
        if best[0] != Intent.UNKNOWN:
            return best[0]

        # Heuristics for common phrasings
        if re.search(r"\brevenue\b", t) and re.search(r"\b(last|prev|previous)\b", t):
            return Intent.REVENUE_TREND
        if re.search(r"\brevenue\b", t):
            return Intent.REVENUE_TREND
        if re.search(r"\binvoice", t):
            return Intent.OUTSTANDING_INVOICES
        if re.search(r"\bcustomer", t):
            return Intent.TOP_CUSTOMERS

        return Intent.UNKNOWN

    def all_intents(self) -> List[str]:
        return [i.value for i in Intent]
