"""OData-style API routes."""
from fastapi import APIRouter

from app.api.routes import (
    auth,
    copilot,
    cost_centers,
    customers,
    invoices,
    payments,
    subscriptions,
    vehicles,
    analytics,
    gl_accounts,
    audit,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(customers.router, prefix="/customers", tags=["customers"])
api_router.include_router(invoices.router, prefix="/invoices", tags=["invoices"])
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])
api_router.include_router(cost_centers.router, prefix="/cost-centers", tags=["cost-centers"])
api_router.include_router(subscriptions.router, prefix="/subscriptions", tags=["subscriptions"])
api_router.include_router(vehicles.router, prefix="/vehicles", tags=["vehicles"])
api_router.include_router(gl_accounts.router, prefix="/gl-accounts", tags=["gl-accounts"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(copilot.router, prefix="/copilot", tags=["copilot"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
