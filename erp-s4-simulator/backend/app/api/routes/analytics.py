"""Analytics routes - KPIs, forecast, anomalies."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Query

from app.analytics.anomaly import AnomalyService
from app.analytics.forecast import ForecastService
from app.analytics.kpis import KPIService
from app.core.security import CurrentUser, get_current_user

router = APIRouter()


@router.get("/kpis/headline")
def headline(_: CurrentUser = Depends(get_current_user)):
    """Executive headline KPIs."""
    return KPIService().headline()


@router.get("/kpis/revenue-timeseries")
def revenue_timeseries(
    months: int = Query(12, ge=1, le=60),
    _: CurrentUser = Depends(get_current_user),
):
    return KPIService().revenue_timeseries(months=months)


@router.get("/kpis/cost-center-utilization")
def cost_center_utilization(_: CurrentUser = Depends(get_current_user)):
    return KPIService().cost_center_utilization()


@router.get("/kpis/top-customers")
def top_customers(
    limit: int = Query(10, ge=1, le=100),
    _: CurrentUser = Depends(get_current_user),
):
    return KPIService().top_customers(limit=limit)


@router.get("/forecast/revenue")
def forecast(
    horizon_months: int = Query(6, ge=1, le=36),
    _: CurrentUser = Depends(get_current_user),
):
    return ForecastService(horizon_months=horizon_months).forecast_revenue()


@router.get("/anomalies/invoices")
def invoice_anomalies(
    limit: int = Query(50, ge=1, le=200),
    _: CurrentUser = Depends(get_current_user),
):
    return AnomalyService().detect_invoice_anomalies(limit=limit)


@router.get("/anomalies/payments")
def payment_anomalies(
    limit: int = Query(50, ge=1, le=200),
    _: CurrentUser = Depends(get_current_user),
):
    return AnomalyService().detect_payment_anomalies(limit=limit)
