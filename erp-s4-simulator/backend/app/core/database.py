"""
Database engine + session management.
PostgreSQL = OLTP transactional source of truth.
DuckDB     = OLAP analytical / KPI warehouse.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    """SQLAlchemy declarative base (CDS view style)."""
    pass


# Ensure data directory exists for DuckDB
os.makedirs(os.path.dirname(settings.DUCKDB_PATH) or ".", exist_ok=True)

engine: Engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yields a transactional session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Context manager for non-FastAPI service code (events, jobs)."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    """Create all tables (idempotent). Real SAP systems use CDS / migrations."""
    # Import all models so SQLAlchemy registers them
    from app.models import (  # noqa: F401
        audit,
        cost_center,
        customer,
        general_ledger,
        invoice,
        payment,
        subscription,
        usage_event,
        user,
        vehicle,
    )
    Base.metadata.create_all(bind=engine)
