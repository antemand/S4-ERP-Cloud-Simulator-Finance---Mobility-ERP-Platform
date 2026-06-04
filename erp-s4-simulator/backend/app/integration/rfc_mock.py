"""
RFC mock - simulates SAP Remote Function Calls.
Useful for legacy systems that cannot use REST/OData.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

logger = logging.getLogger("erp.integration.rfc")


class RFCMock:
    """In-memory RFC stub - replace with PyRFC/SAP JCo in production."""

    _REGISTRY: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def call(cls, function_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("RFC call: %s params=%s", function_name, list(params.keys()))
        handler = getattr(cls, f"_rfc_{function_name}", None)
        if handler:
            return handler(params)
        return cls._rfc_default(function_name, params)

    # --- Example RFC: read customer master ---
    @classmethod
    def _rfc_BAPI_CUSTOMER_GETLIST(cls, params: Dict[str, Any]) -> Dict[str, Any]:
        from app.core.database import session_scope
        from app.models.customer import Customer

        with session_scope() as db:
            rows = db.query(Customer).limit(int(params.get("MAXROWS", 100))).all()
        return {
            "CUSTOMERS": [
                {
                    "KUNNR": c.customer_number,
                    "NAME1": c.name,
                    "ORT01": c.city,
                    "LAND1": c.country,
                }
                for c in rows
            ]
        }

    @classmethod
    def _rfc_default(cls, function_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "FUNCTION": function_name,
            "STATUS": "OK",
            "ID": str(uuid.uuid4()),
            "TIMESTAMP": datetime.now(tz=timezone.utc).isoformat(),
            "PARAMS": params,
        }
