"""
Application configuration (12-factor).
Centralized settings - mirrors SAP transaction 'SM30' style configuration table.
"""
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- General ----
    APP_NAME: str = "ERP-S4-Simulator"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    API_PREFIX: str = "/odata"

    # ---- Backend ----
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000

    # ---- Security ----
    JWT_SECRET: str = "CHANGE-ME"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRES_MINUTES: int = 720

    # ---- PostgreSQL (OLTP) ----
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "erp_s4"
    POSTGRES_USER: str = "erp_admin"
    POSTGRES_PASSWORD: str = "erp_pwd"

    # ---- DuckDB (OLAP) ----
    DUCKDB_PATH: str = "/data/analytics.duckdb"

    # ---- AI Copilot ----
    COPILOT_ENABLED: bool = True
    COPILOT_LLM_MODE: str = "template"  # template | openai
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    # ---- Forecasting / Anomaly ----
    FORECAST_HORIZON_MONTHS: int = 6
    ANOMALY_CONTAMINATION: float = 0.05

    # ---- Integration ----
    WEBHOOK_OUTBOUND_URL: Optional[str] = None
    EVENT_MESH_ENABLED: bool = True

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def cors_origins(self) -> List[str]:
        return [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://localhost:8000",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
            "*",  # ERP internal frontend, relaxed for simulator
        ]


@lru_cache
def get_settings() -> Settings:
    """Singleton settings accessor."""
    return Settings()


settings = get_settings()
