"""
Copilot service - the main orchestrator.

Pipeline:
  1. Intent classification
  2. SQL generation (template-based, schema-scoped)
  3. SQL guardrails validation
  4. Query execution
  5. Insight generation

Mirrors SAP Joule / SAP Build Code Joule architecture.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.guardrails import SQLGuardrails
from app.ai.insights import InsightEngine
from app.ai.intent import Intent, IntentClassifier
from app.ai.sql_generator import SQLGenerator
from app.analytics.anomaly import AnomalyService
from app.analytics.forecast import ForecastService
from app.core.database import session_scope

logger = logging.getLogger("erp.ai.copilot")


class CopilotService:
    """Main copilot orchestrator."""

    def __init__(self):
        self.intent = IntentClassifier()
        self.sql_gen = SQLGenerator()
        self.guard = SQLGuardrails()
        self.insight = InsightEngine()

    def ask(self, question: str, actor: str = "system") -> Dict[str, Any]:
        """
        Process a natural language question and return:
          - intent
          - sql (validated, READ-ONLY)
          - rows
          - insight (natural language explanation)
          - meta
        """
        intent = self.intent.classify(question)
        logger.info("Copilot intent=%s question=%r", intent, question)

        # Special intents route to dedicated services
        if intent == Intent.FORECAST:
            return self._handle_forecast(question, intent)
        if intent == Intent.ANOMALIES:
            return self._handle_anomalies(question, intent)

        # SQL flow
        sql, sql_explanation = self.sql_gen.generate(intent, question)
        ok, reason = self.guard.validate(sql)
        if not ok:
            return {
                "intent": intent.value,
                "question": question,
                "sql": None,
                "guardrails": {"ok": False, "reason": reason},
                "rows": [],
                "row_count": 0,
                "insight": f"⚠️ Cannot execute this query: {reason}",
            }
        # Execute
        rows = self._run_query(sql)
        insight = self.insight.explain(intent.value, rows, {"question": question})
        return {
            "intent": intent.value,
            "question": question,
            "sql": sql,
            "sql_explanation": sql_explanation,
            "guardrails": {"ok": True, "reason": "ok"},
            "rows": rows,
            "row_count": len(rows),
            "insight": insight,
        }

    def _run_query(self, sql: str) -> List[Dict[str, Any]]:
        try:
            with session_scope() as db:
                result = db.execute(text(sql))
                cols = result.keys()
                return [dict(zip(cols, row)) for row in result.fetchall()]
        except Exception as e:  # noqa: BLE001
            logger.exception("Copilot SQL failed: %s", e)
            return [{"error": str(e)}]

    # ----- Special handlers -----
    def _handle_forecast(self, question: str, intent: Intent) -> Dict:
        fc = ForecastService()
        result = fc.forecast_revenue()
        rows = result.get("forecast", [])
        insight = self.insight.explain(
            "forecast", rows, {"method": result.get("method"), "forecast": rows}
        )
        return {
            "intent": intent.value,
            "question": question,
            "sql": None,
            "sql_explanation": "Forecast handled by Prophet / linear fallback",
            "guardrails": {"ok": True, "reason": "ok"},
            "rows": rows,
            "row_count": len(rows),
            "insight": insight,
            "method": result.get("method"),
            "history": result.get("history", []),
        }

    def _handle_anomalies(self, question: str, intent: Intent) -> Dict:
        svc = AnomalyService()
        inv = svc.detect_invoice_anomalies()
        pay = svc.detect_payment_anomalies()
        combined = inv + pay
        combined.sort(key=lambda x: x.get("anomaly_score", 0))
        insight = self.insight.explain("anomalies", combined)
        return {
            "intent": intent.value,
            "question": question,
            "sql": None,
            "guardrails": {"ok": True, "reason": "ok"},
            "rows": combined[:20],
            "row_count": len(combined),
            "insight": insight,
        }
