"""
Forecast service - revenue forecasting using Prophet (or linear fallback).

Mirrors SAP IBP (Integrated Business Planning) demand forecast concept.
"""
from __future__ import annotations

import logging
import math
from datetime import date, timedelta
from typing import Dict, List

from app.analytics.kpis import KPIService

logger = logging.getLogger("erp.analytics.forecast")


class ForecastService:
    """Forecast future revenue using Prophet (preferred) or simple linear model (fallback)."""

    def __init__(self, horizon_months: int = 6):
        self.horizon = horizon_months

    def forecast_revenue(self) -> Dict:
        kpi = KPIService()
        history = kpi.revenue_timeseries(months=24)
        if not history or len(history) < 3:
            return {
                "horizon_months": self.horizon,
                "method": "insufficient_data",
                "forecast": [],
                "history": history,
            }
        try:
            return self._forecast_prophet(history)
        except Exception:  # noqa: BLE001
            logger.exception("Prophet failed, falling back to linear")
            return self._forecast_linear(history)

    def _forecast_prophet(self, history: List[Dict]) -> Dict:
        from prophet import Prophet  # heavy import
        import pandas as pd

        df = pd.DataFrame([
            {"ds": h["month"] + "-01", "y": h["revenue"]} for h in history
        ])
        m = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False)
        m.fit(df)
        future = m.make_future_dataframe(periods=self.horizon, freq="MS")
        fcst = m.predict(future)
        forecast = []
        for _, row in fcst.tail(self.horizon).iterrows():
            forecast.append({
                "month": row["ds"].strftime("%Y-%m"),
                "yhat": round(float(max(0, row["yhat"])), 2),
                "yhat_lower": round(float(max(0, row["yhat_lower"])), 2),
                "yhat_upper": round(float(max(0, row["yhat_upper"])), 2),
            })
        return {
            "horizon_months": self.horizon,
            "method": "prophet",
            "forecast": forecast,
            "history": history,
        }

    def _forecast_linear(self, history: List[Dict]) -> Dict:
        """Simple least-squares linear trend as a robust fallback."""
        n = len(history)
        xs = list(range(n))
        ys = [h["revenue"] for h in history]
        mean_x = sum(xs) / n
        mean_y = sum(ys) / n
        num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
        den = sum((x - mean_x) ** 2 for x in xs)
        slope = num / den if den else 0
        intercept = mean_y - slope * mean_x
        # Std for rough band
        residuals = [y - (slope * x + intercept) for x, y in zip(xs, ys)]
        sigma = math.sqrt(sum(r * r for r in residuals) / max(1, n - 1))

        forecast = []
        last = history[-1]
        year, month = map(int, last["month"].split("-"))
        for i in range(1, self.horizon + 1):
            month += 1
            if month > 12:
                month = 1
                year += 1
            x = n + i - 1
            yhat = max(0.0, slope * x + intercept)
            forecast.append({
                "month": f"{year:04d}-{month:02d}",
                "yhat": round(yhat, 2),
                "yhat_lower": round(max(0, yhat - 1.96 * sigma), 2),
                "yhat_upper": round(yhat + 1.96 * sigma, 2),
            })
        return {
            "horizon_months": self.horizon,
            "method": "linear_regression_fallback",
            "forecast": forecast,
            "history": history,
        }
