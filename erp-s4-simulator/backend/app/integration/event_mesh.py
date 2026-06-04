"""
Event Mesh client - simulates SAP Enterprise Event Mesh.
In production this would be a real EM publish/subscribe client.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from app.core.config import settings

logger = logging.getLogger("erp.integration.mesh")


class EventMeshClient:
    """Mock event mesh client that mirrors SAP EM semantics."""

    def __init__(self):
        self._subscriptions: List[str] = []
        self._buffer: List[Dict[str, Any]] = []

    def subscribe(self, topic: str) -> None:
        if not settings.EVENT_MESH_ENABLED:
            return
        if topic not in self._subscriptions:
            self._subscriptions.append(topic)
            logger.info("Subscribed to EM topic: %s", topic)

    def publish(self, topic: str, event: Dict[str, Any]) -> None:
        if not settings.EVENT_MESH_ENABLED:
            return
        self._buffer.append({"topic": topic, "event": event})
        logger.info("EM publish topic=%s event_id=%s", topic, event.get("event_id"))

    def recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self._buffer[-limit:][::-1]

    def list_subscriptions(self) -> List[str]:
        return list(self._subscriptions)
