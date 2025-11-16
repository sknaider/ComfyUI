"""
Tests for Enterprise Configuration Module
"""
import pytest
import os
from enterprise.config import Settings, load_settings


class TestSettings:
    """Tests for Settings"""

    def test_default_settings(self):
        """Test default settings values"""
        settings = Settings()

        assert settings.env == "development"
        assert settings.debug == False
        assert settings.host == "127.0.0.1"
        assert settings.port == 8188

    def test_environment_override(self, monkeypatch):
        """Test environment variable override"""
        monkeypatch.setenv("COMFY_ENV", "production")
        monkeypatch.setenv("COMFY_DEBUG", "true")
        monkeypatch.setenv("COMFY_PORT", "9000")

        settings = Settings()

        assert settings.env == "production"
        assert settings.debug == True
        assert settings.port == 9000

    def test_is_production(self):
        """Test production check"""
        settings = Settings(env="production")
        assert settings.is_production == True

        settings = Settings(env="development")
        assert settings.is_production == False

    def test_is_development(self):
        """Test development check"""
        settings = Settings(env="development")
        assert settings.is_development == True

        settings = Settings(env="production")
        assert settings.is_development == False

    def test_database_config(self):
        """Test database configuration"""
        settings = Settings(
            database_url="postgresql://user:pass@localhost/db",
            database_pool_size=20,
            database_max_overflow=40
        )

        db_config = settings.get_database_config()

        assert db_config["url"] == "postgresql://user:pass@localhost/db"
        assert db_config["pool_size"] == 20
        assert db_config["max_overflow"] == 40

    def test_redis_config(self):
        """Test Redis configuration"""
        settings = Settings(
            redis_enabled=True,
            redis_url="redis://localhost:6379/0",
            redis_ttl=7200
        )

        redis_config = settings.get_redis_config()

        assert redis_config is not None
        assert redis_config["url"] == "redis://localhost:6379/0"
        assert redis_config["ttl"] == 7200

    def test_redis_config_disabled(self):
        """Test Redis config when disabled"""
        settings = Settings(redis_enabled=False)

        redis_config = settings.get_redis_config()

        assert redis_config is None

    def test_jwt_config(self):
        """Test JWT configuration"""
        settings = Settings(
            jwt_secret="test-secret",
            jwt_algorithm="HS256",
            jwt_access_token_expire_minutes=60
        )

        jwt_config = settings.get_jwt_config()

        assert jwt_config["secret"] == "test-secret"
        assert jwt_config["algorithm"] == "HS256"
        assert jwt_config["access_token_expire_minutes"] == 60
