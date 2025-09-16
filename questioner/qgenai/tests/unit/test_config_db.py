"""
Unit tests for configuration and database connection modules.

Tests the config_service and database_connection modules to ensure
proper environment variable handling and database connectivity.
"""

import pytest
from unittest.mock import patch, AsyncMock
from sqlalchemy.ext.asyncio import AsyncSession

# Add the src directory to the path for imports
import sys
from pathlib import Path
src_path = Path(__file__).parent.parent.parent / "apps" / "src"
sys.path.insert(0, str(src_path))

from utils.config_service import Settings, get_settings
from database_connection.database_connection import (
    get_db,
    create_dev_tables,
)


class TestConfigParsing:
    """Test configuration parsing and validation."""

    def test_config_with_database_url_development(self, monkeypatch):
        """Test that DATABASE_URL is required in development mode."""
        monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///test.db")
        monkeypatch.setenv("ENVIRONMENT", "development")

        # Clear the cache to get fresh settings
        get_settings.cache_clear()

        settings = get_settings()
        assert settings.DATABASE_URL == "sqlite+aiosqlite:///test.db"
        assert settings.ENVIRONMENT == "development"
        assert settings.CHROMA_PERSIST_DIR == "./chroma_db"
        assert settings.FILE_MAX_SIZE_BYTES == 52428800

    def test_config_missing_database_url_development_raises_error(self, monkeypatch):
        """Test that missing DATABASE_URL in development raises ValueError."""
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.setenv("ENVIRONMENT", "development")

        # Clear the cache to get fresh settings
        get_settings.cache_clear()

        with pytest.raises(ValueError, match="DATABASE_URL is required"):
            Settings()

    def test_config_missing_database_url_test_allowed(self, monkeypatch):
        """Test that missing DATABASE_URL is allowed in test environment."""
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.setenv("ENVIRONMENT", "test")

        # Clear the cache to get fresh settings
        get_settings.cache_clear()

        settings = Settings()
        assert settings.DATABASE_URL is None
        assert settings.ENVIRONMENT == "test"

    def test_config_optional_fields(self, monkeypatch):
        """Test optional configuration fields."""
        monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///test.db")
        monkeypatch.setenv("ENVIRONMENT", "test")
        monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
        monkeypatch.setenv("ARTIFACTS_DIR", "./custom/artifacts")

        # Clear the cache to get fresh settings
        get_settings.cache_clear()

        settings = get_settings()
        assert settings.OPENAI_API_KEY == "test-openai-key"
        assert settings.ANTHROPIC_API_KEY == "test-anthropic-key"
        assert settings.ARTIFACTS_DIR == "./custom/artifacts"

    def test_config_invalid_environment_raises_error(self, monkeypatch):
        """Test that invalid ENVIRONMENT raises ValueError."""
        monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///test.db")
        monkeypatch.setenv("ENVIRONMENT", "invalid")

        with pytest.raises(ValueError, match="ENVIRONMENT must be one of"):
            Settings()


class TestDatabaseConnection:
    """Test database connection functionality."""

    @pytest.mark.asyncio
    async def test_create_dev_tables(self, monkeypatch):
        """Test that create_dev_tables executes without error."""
        monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
        monkeypatch.setenv("ENVIRONMENT", "test")

        # Clear the cache to get fresh settings
        get_settings.cache_clear()

        # Import after setting environment variables
        from database_connection.database_connection import create_dev_tables

        # This should not raise an exception
        await create_dev_tables()

    @pytest.mark.asyncio
    async def test_get_db_yields_session(self, monkeypatch):
        """Test that get_db dependency yields an AsyncSession."""
        monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
        monkeypatch.setenv("ENVIRONMENT", "test")

        # Clear the cache to get fresh settings
        get_settings.cache_clear()

        # Import after setting environment variables
        from database_connection.database_connection import get_db

        # Test that get_db yields an AsyncSession
        async for session in get_db():
            assert isinstance(session, AsyncSession)
            # Only test the first yielded session
            break