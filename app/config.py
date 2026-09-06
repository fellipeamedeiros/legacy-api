"""Application configuration, loaded from environment variables.

No sensitive value (credentials, API keys, connection strings) should be
hardcoded in the source code. All the values below have safe defaults for
local development and can be overridden via environment variables or a
``.env`` file (see ``.env.example``).
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="LEGACY_API_", extra="ignore")

    db_conn_string: str = Field(default="sqlite:///./customers.db")
    api_key: str = Field(default="", description="API key for the external reporting service")
    admin_user: str = Field(default="admin")
    admin_password: str = Field(default="")
    external_service_url: str = Field(default="http://localhost:8080/legacy-report-endpoint")
    discount_limit: float = Field(default=0.35, description="Maximum discount percentage allowed")
    late_interest_rate: float = Field(default=0.02, description="Daily interest rate for late payments")


settings = Settings()
