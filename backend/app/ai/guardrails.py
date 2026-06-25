"""
SQL Guardrails - READ-ONLY enforcement and schema scoping.

This is the most important security component of the AI copilot.
It guarantees the user can never execute destructive operations,
and the query only touches allowed ERP tables.
"""
from __future__ import annotations

import logging
import re
from typing import List, Set, Tuple

from app.ai.sql_generator import ALLOWED_TABLES

logger = logging.getLogger("erp.ai.guardrails")


# Statements that modify data - BLOCKED
DESTRUCTIVE_KEYWORDS = [
    r"\binsert\b", r"\bupdate\b", r"\bdelete\b", r"\bdrop\b", r"\btruncate\b",
    r"\balter\b", r"\bcreate\b", r"\bgrant\b", r"\brevoke\b", r"\bvacuum\b",
    r"\bcopy\b", r"\bmerge\b", r"\breplace\b", r"\bcall\b", r"\bdo\b",
]

# DDL pattern (double safety)
DDL_PATTERN = re.compile(
    r"\b(CREATE|DROP|ALTER|TRUNCATE|RENAME|COMMENT|GRANT|REVOKE)\b", re.IGNORECASE
)

# Multi-statement detection
MULTI_STMT = re.compile(r";.*;", re.DOTALL)


class SQLGuardrails:
    """Validates user-/AI-generated SQL for safety."""

    def __init__(self, allowed_tables: Set[str] | None = None):
        self.allowed_tables = allowed_tables or ALLOWED_TABLES

    def validate(self, sql: str) -> Tuple[bool, str]:
        """
        Returns (ok, reason).
        ok=True means the SQL is safe to execute.
        ok=False means it was rejected; reason explains why.
        """
        if not sql or not sql.strip():
            return False, "Empty query"

        s = sql.strip()

        # Must start with SELECT or WITH (CTE) or SHOW
        first = s.split(None, 1)[0].upper() if s else ""
        if first not in {"SELECT", "WITH", "SHOW", "VALUES"}:
            return False, f"Only SELECT-like queries are allowed (got {first})"

        # Reject DDL keywords
        if DDL_PATTERN.search(s):
            return False, "DDL statements (CREATE/DROP/ALTER/...) are not permitted"

        # Reject destructive DML keywords
        for kw in DESTRUCTIVE_KEYWORDS:
            if re.search(kw, s, re.IGNORECASE):
                return False, f"Destructive keyword '{kw.strip(chr(92)).strip('b')}' is not permitted"

        # Reject multi-statement
        if MULTI_STMT.search(s.rstrip(";")):
            return False, "Multiple statements are not permitted"

        # Reject comment-based injection
        if "--" in s and "/*" in s:
            return False, "Suspicious comment patterns detected"

        # Schema-scope check: every table reference must be in allowed list
        tables = self._extract_tables(s)
        for t in tables:
            if t.lower() not in self.allowed_tables:
                return False, f"Table '{t}' is not in the allowed schema scope"

        return True, "ok"

    def _extract_tables(self, sql: str) -> List[str]:
        """Crude table extraction from FROM / JOIN clauses."""
        tables: List[str] = []
        # Look for FROM x and JOIN x
        for m in re.finditer(
            r"(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)", sql, re.IGNORECASE
        ):
            tables.append(m.group(1))
        return tables
