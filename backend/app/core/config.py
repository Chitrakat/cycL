from __future__ import annotations

import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    DATABASE_URL: str = "sqlite:///./cycl.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    CORS_ORIGINS: str = ""
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "Cycling Workout API"

    model_config = SettingsConfigDict(
        env_file=None if os.getenv("VERCEL") else ".env",
        case_sensitive=True,
        from_attributes=True,
        extra="ignore",
    )

    def get_cors_origins(self) -> list[str]:
        """Get CORS origins as a list."""
        if not self.CORS_ORIGINS:
            return []
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


settings = Settings()
