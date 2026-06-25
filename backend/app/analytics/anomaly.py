"""
Anomaly detection service - using Isolation Forest.

Detects unusual invoices / payments that might indicate fraud, errors,
or exceptional business events.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List

from app.core.config import settings
from app.core.database import session_scope
from app.models.invoice import Invoice
from app.models.payment import Payment

logger = logging.getLogger("erp.analytics.anomaly")


class AnomalyService:
    def __init__(self, contamination: float | None = None):
        self.contamination = contamination or settings.ANOMALY_CONTAMINATION

    def detect_invoice_anomalies(self, limit: int = 50) -> List[Dict]:
        """Find invoices that look statistically unusual (size / value / age)."""
        with session_scope() as db:
            invoices = (
                db.query(Invoice)
                .filter(Invoice.status != "CANCELLED")
                .order_by(Invoice.invoice_date.desc())
                .limit(500)
                .all()
            )
        if len(invoices) < 5:
            return []
        # Build feature matrix
        import numpy as np
        X = np.array([
            [float(i.gross_amount), float(i.net_amount), float(i.tax_amount),
             (date.today() - i.invoice_date).days]
            for i in invoices
        ])
        try:
            from sklearn.ensemble import IsolationForest
            clf = IsolationForest(contamination=self.contamination, random_state=42)
            labels = clf.fit_predict(X)
            scores = clf.decision_function(X)
        except Exception:  # noqa: BLE001
            logger.exception("sklearn unavailable, using z-score fallback")
            labels, scores = self._zscore_fallback(X)

        anomalies: List[Dict] = []
        for inv, lbl, sc in zip(invoices, labels, scores):
            if lbl == -1:
                anomalies.append({
                    "invoice_id": inv.id,
                    "invoice_number": inv.invoice_number,
                    "customer_id": inv.customer_id,
                    "gross_amount": float(inv.gross_amount),
                    "invoice_date": inv.invoice_date.isoformat(),
                    "status": inv.status,
                    "anomaly_score": round(float(sc), 4),
                    "reason": "Isolation Forest flagged as outlier (amount, age, or pattern)",
                })
        anomalies.sort(key=lambda x: x["anomaly_score"])  # most anomalous first
        return anomalies[:limit]

    def _zscore_fallback(self, X) -> tuple:
        import numpy as np
        mean = X.mean(axis=0)
        std = X.std(axis=0) + 1e-9
        z = (X - mean) / std
        zmax = np.abs(z).max(axis=1)
        labels = np.where(zmax > 2.5, -1, 1)
        scores = -zmax
        return labels, scores

    def detect_payment_anomalies(self, limit: int = 50) -> List[Dict]:
        with session_scope() as db:
            pays = db.query(Payment).order_by(Payment.payment_date.desc()).limit(500).all()
        if len(pays) < 5:
            return []
        import numpy as np
        X = np.array([
            [float(p.amount),
             {"BANK_TRANSFER": 1, "SEPA": 2, "CARD": 3, "CASH": 4, "DIRECT_DEBIT": 5}.get(p.payment_method, 0),
             (date.today() - p.payment_date).days]
            for p in pays
        ])
        try:
            from sklearn.ensemble import IsolationForest
            clf = IsolationForest(contamination=self.contamination, random_state=42)
            labels = clf.fit_predict(X)
            scores = clf.decision_function(X)
        except Exception:  # noqa: BLE001
            labels, scores = self._zscore_fallback(X)
        result = []
        for p, lbl, sc in zip(pays, labels, scores):
            if lbl == -1:
                result.append({
                    "payment_id": p.id,
                    "payment_number": p.payment_number,
                    "amount": float(p.amount),
                    "payment_date": p.payment_date.isoformat(),
                    "payment_method": p.payment_method,
                    "anomaly_score": round(float(sc), 4),
                    "reason": "Unusual payment amount or pattern",
                })
        result.sort(key=lambda x: x["anomaly_score"])
        return result[:limit]
