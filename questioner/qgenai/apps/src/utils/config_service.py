"""
Configuration service for QGenAI application.

This module provides application settings using Pydantic BaseSettings for
environment variable management and validation.
"""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings
from pydantic import field_validator, model_validator, ConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database configuration
    DATABASE_URL: Optional[str] = None

    # Storage configuration
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    ARTIFACTS_DIR: str = "./upload/artifacts"

    # API keys (optional)
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    # File handling
    FILE_MAX_SIZE_BYTES: int = 52428800  # 50MB

    # Environment
    ENVIRONMENT: str = "development"

    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True
    )

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment is one of allowed values."""
        allowed = {"development", "test", "production"}
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}, got: {v}")
        return v

    @model_validator(mode="after")
    def validate_database_url_requirement(self) -> "Settings":
        """Validate DATABASE_URL is provided except in test environment."""
        if self.ENVIRONMENT != "test" and not self.DATABASE_URL:
            raise ValueError(
                "DATABASE_URL is required for non-test environments. "
                "Please set the DATABASE_URL environment variable."
            )
        return self


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings singleton.

    Returns:
        Settings: Cached settings instance
    """
    return Settings()