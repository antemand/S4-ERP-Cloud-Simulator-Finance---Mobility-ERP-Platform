"""
Webhook outbound adapter - sends events to external systems
(SAP Integration Suite, MuleSoft, etc.).
"""
from __future__ import annotations

import logging
from typing import Any, Dict

import httpx

from app.core.config import settings

logger = logging.getLogger("erp.integration.webhook")


class WebhookAdapter:
    """Sends events to a configured outbound webhook (BTP integration suite)."""

    def __init__(self, url: str | None = None):
        self.url = url or settings.WEBHOOK_OUTBOUND_URL

    async def post(self, event: Dict[str, Any]) -> bool:
        if not self.url:
            logger.debug("No WEBHOOK_OUTBOUND_URL configured - skipping")
            return False
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.post(self.url, json=event)
                r.raise_for_status()
                logger.info("Webhook delivered to %s (status=%s)", self.url, r.status_code)
                return True
        except Exception as e:  # noqa: BLE001
            logger.exception("Webhook delivery failed: %s", e)
            return False
