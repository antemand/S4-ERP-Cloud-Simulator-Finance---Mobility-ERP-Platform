"""Analytics layer (DuckDB OLAP warehouse + KPI + ML)."""
from app.analytics.duck import DuckAnalytics  # noqa: F401
from app.analytics.kpis import KPIService  # noqa: F401
from app.analytics.forecast import ForecastService  # noqa: F401
from app.analytics.anomaly import AnomalyService  # noqa: F401
