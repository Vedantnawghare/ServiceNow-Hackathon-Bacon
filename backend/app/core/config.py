from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "BEACON"
    APP_ENV: str = "development"
    DEMO_MODE: bool = True
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/beacon_db"
    SQLITE_FALLBACK_URL: str = f"sqlite:///{(BACKEND_DIR / 'beacon_local.db').as_posix()}"

    # Security / Auth
    JWT_SECRET_KEY: str = "beacon-dev-secret-change-me-in-production-64chars-minimum-ok"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080

    # OIDC / SAML integration-ready configuration
    SSO_ENABLED: bool = False
    OIDC_ISSUER_URL: str = ""
    OIDC_CLIENT_ID: str = ""
    OIDC_CLIENT_SECRET: str = ""
    OIDC_REDIRECT_URI: str = "http://localhost:5173/auth/callback"

    # ServiceNow Integration
    SERVICENOW_MODE: str = "simulation"  # "live" or "simulation"
    SERVICENOW_INSTANCE_URL: str = ""
    SERVICENOW_USERNAME: str = ""
    SERVICENOW_PASSWORD: str = ""
    SERVICENOW_CLIENT_ID: str = ""
    SERVICENOW_CLIENT_SECRET: str = ""
    SERVICENOW_TABLE_NAME: str = "x_beacon_wellbeing_case"
    SERVICENOW_FLOW_WEBHOOK_URL: str = ""
    SERVICENOW_TIMEOUT_SECONDS: int = 10

    # Optional LLM summarizer
    LLM_SUMMARIZER_ENABLED: bool = False
    LLM_API_KEY: str = ""
    LLM_MODEL: str = ""

    # Privacy aggregate threshold (minimum number of students in a cohort before displaying trends)
    MIN_AGGREGATE_COHORT_SIZE: int = 5

    model_config = SettingsConfigDict(
        env_file=[str(BACKEND_DIR / ".env"), str(ROOT_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
