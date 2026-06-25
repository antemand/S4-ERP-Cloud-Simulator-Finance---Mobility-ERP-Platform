"""
FastAPI application entrypoint.

ERP S/4HANA Cloud Simulator - Finance & Mobility Platform.

Strict Clean Core architecture:
  - API routes delegate to services
  - Services publish domain events
  - Listeners handle GL posting + analytics
"""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes import api_router
from app.core.config import settings
from app.core.database import init_db
from app.core.events import publish_async
from app.core.events import DomainEvent
from app.core.logging import configure_logging
from app.events.listeners import register_all_listeners

logger = logging.getLogger("erp")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup + shutdown hooks."""
    configure_logging()
    logger.info("Starting %s v%s - env=%s", settings.APP_NAME, __version__, settings.APP_ENV)

    # Init DB
    try:
        init_db()
        logger.info("Database initialized (or already exists)")
    except Exception as e:  # noqa: BLE001
        logger.exception("DB init failed: %s", e)

    # Register event listeners
    register_all_listeners()
    logger.info("Domain event listeners registered")

    yield

    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title="ERP S/4HANA Cloud Simulator",
    description=(
        "Enterprise ERP simulator for **Finance & Mobility** operations. "
        "Implements SAP S/4HANA Clean Core architecture: ABAP-style service layer, "
        "OData V4 API, event-driven integration, KPI/forecast analytics, and AI Copilot."
    ),
    version=__version__,
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Middleware: timing + event log ----------
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    dur = (time.time() - start) * 1000
    response.headers["X-Process-Time-ms"] = f"{dur:.1f}"
    if request.url.path.startswith("/odata/") and not request.url.path.endswith("/health"):
        publish_async(
            DomainEvent(
                event_type="api_call",
                aggregate_type="API",
                aggregate_id=request.url.path,
                actor="http",
                payload={
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round(dur, 2),
                },
            )
        )
    return response


# ---------- Mount API ----------
app.include_router(api_router, prefix=settings.API_PREFIX)


# ---------- Health ----------
@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok", "version": __version__, "env": settings.APP_ENV}


@app.get("/", tags=["meta"])
def root():
    return {
        "name": settings.APP_NAME,
        "version": __version__,
        "docs": "/docs",
        "redoc": "/redoc",
        "api_prefix": settings.API_PREFIX,
    }


# ---------- Global error handler ----------
@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "message": "An unexpected error occurred", "details": {"error": str(exc)}},
    )
