"""
DuckDB connection manager.

DuckDB is the OLAP warehouse - aggregates OLTP data from PostgreSQL into
a columnar store for fast analytical queries (HANA calc view simulation).
"""
from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from typing import Iterator

import duckdb
import pandas as pd

from app.core.config import settings
from app.core.database import engine

logger = logging.getLogger("erp.analytics")


class DuckAnalytics:
    """DuckDB-based analytical store.

    Loads snapshots of relevant tables from PostgreSQL into DuckDB for
    fast aggregations. In a real SAP HANA system this would be columnar
    CDS analytical views materialized automatically.
    """

    def __init__(self, path: str | None = None):
        self.path = path or settings.DUCKDB_PATH
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self._conn: duckdb.DuckDBPyConnection | None = None

    # ---------- Connection mgmt ----------
    def __enter__(self) -> "DuckAnalytics":
        self._conn = duckdb.connect(self.path)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    @property
    def conn(self) -> duckdb.DuckDBPyConnection:
        if not self._conn:
            self._conn = duckdb.connect(self.path)
        return self._conn

    # ---------- ETL from PostgreSQL ----------
    def _load_table(self, table: str, query: str | None = None) -> int:
        """Load data from PostgreSQL into a DuckDB table."""
        sql = query or f"SELECT * FROM public.{table}"
        df = pd.read_sql(sql, engine)
        self.conn.register(f"df_{table}", df)
        self.conn.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM df_{table}")
        self.conn.unregister(f"df_{table}")
        return len(df)

    def refresh_all_kpis(self) -> dict:
        """Snapshot critical tables and rebuild KPI cache."""
        counts = {}
        for tbl in [
            "invoices", "invoice_items", "payments", "payment_allocations",
            "customers", "cost_centers", "subscriptions", "billing_cycles",
            "vehicles", "gl_entries",
        ]:
            try:
                counts[tbl] = self._load_table(tbl)
            except Exception as e:  # noqa: BLE001
                logger.warning("Could not load %s: %s", tbl, e)
                counts[tbl] = 0
        logger.info("DuckDB ETL done: %s", counts)
        return counts

    # ---------- Direct query ----------
    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        cur = self.conn.execute(sql, params)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchall()
        return [dict(zip(cols, r)) for r in rows]
