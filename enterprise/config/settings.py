"""
Application Settings
Pydantic-based settings with environment variable support
"""
import os
from typing import Optional, List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Enterprise application settings

    Environment variables:
    - COMFY_ENV: Environment (development, staging, production)
    - COMFY_DEBUG: Debug mode
    - COMFY_HOST: Server host
    - COMFY_PORT: Server port
    - COMFY_DATABASE_URL: Database connection string
    - COMFY_REDIS_URL: Redis connection string
    - COMFY_JWT_SECRET: JWT secret key
    - COMFY_MASTER_KEY: Master encryption key
    - etc.
    """

    model_config = SettingsConfigDict(
        env_prefix="COMFY_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Environment
    env: str = Field(default="development", description="Environment (development, staging, production)")
    debug: bool = Field(default=False, description="Debug mode")

    # Server
    host: str = Field(default="127.0.0.1", description="Server host")
    port: int = Field(default=8188, description="Server port")
    workers: int = Field(default=1, description="Number of workers")

    # Security
    jwt_secret: str = Field(default="change-me-in-production", description="JWT secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_access_token_expire_minutes: int = Field(default=30, description="Access token expiration")
    jwt_refresh_token_expire_days: int = Field(default=7, description="Refresh token expiration")

    master_key: Optional[str] = Field(default=None, description="Master encryption key for secrets")
    api_key_prefix: str = Field(default="comfy", description="API key prefix")

    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_default: int = Field(default=60, description="Default rate limit (requests/minute)")
    rate_limit_burst: int = Field(default=100, description="Burst size")

    # Database
    database_url: str = Field(
        default="sqlite:///./comfyui.db",
        description="Database connection string"
    )
    database_pool_size: int = Field(default=10, description="Database connection pool size")
    database_max_overflow: int = Field(default=20, description="Database max overflow")

    # Redis
    redis_url: Optional[str] = Field(default=None, description="Redis connection string")
    redis_enabled: bool = Field(default=False, description="Enable Redis caching")
    redis_ttl: int = Field(default=3600, description="Redis TTL in seconds")

    # Observability
    log_level: str = Field(default="INFO", description="Log level")
    log_format: str = Field(default="json", description="Log format (json, text)")
    log_file: Optional[str] = Field(default=None, description="Log file path")

    metrics_enabled: bool = Field(default=True, description="Enable metrics collection")
    metrics_namespace: str = Field(default="comfyui", description="Metrics namespace")

    tracing_enabled: bool = Field(default=False, description="Enable distributed tracing")
    tracing_sample_rate: float = Field(default=0.1, description="Tracing sample rate")

    # CORS
    cors_enabled: bool = Field(default=False, description="Enable CORS")
    cors_origins: List[str] = Field(default=["*"], description="Allowed origins")

    # TLS/SSL
    tls_enabled: bool = Field(default=False, description="Enable TLS")
    tls_keyfile: Optional[str] = Field(default=None, description="TLS key file")
    tls_certfile: Optional[str] = Field(default=None, description="TLS cert file")

    # File Upload
    max_upload_size: int = Field(default=100 * 1024 * 1024, description="Max upload size (bytes)")

    # Multi-user
    multi_user: bool = Field(default=False, description="Enable multi-user mode")

    # Custom Nodes
    disable_all_custom_nodes: bool = Field(default=False, description="Disable all custom nodes")
    custom_nodes_whitelist: List[str] = Field(default=[], description="Custom nodes whitelist")

    # Directories
    output_directory: Optional[str] = Field(default=None, description="Output directory")
    input_directory: Optional[str] = Field(default=None, description="Input directory")
    user_directory: Optional[str] = Field(default=None, description="User directory")

    # Performance
    cpu_only: bool = Field(default=False, description="CPU only mode")
    gpu_index: Optional[int] = Field(default=None, description="GPU index")
    highvram: bool = Field(default=False, description="High VRAM mode")
    normalvram: bool = Field(default=False, description="Normal VRAM mode")
    lowvram: bool = Field(default=False, description="Low VRAM mode")

    @property
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.env.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.env.lower() == "development"

    def get_database_config(self) -> dict:
        """Get database configuration"""
        return {
            "url": self.database_url,
            "pool_size": self.database_pool_size,
            "max_overflow": self.database_max_overflow
        }

    def get_redis_config(self) -> Optional[dict]:
        """Get Redis configuration"""
        if not self.redis_enabled or not self.redis_url:
            return None

        return {
            "url": self.redis_url,
            "ttl": self.redis_ttl
        }

    def get_jwt_config(self) -> dict:
        """Get JWT configuration"""
        return {
            "secret": self.jwt_secret,
            "algorithm": self.jwt_algorithm,
            "access_token_expire_minutes": self.jwt_access_token_expire_minutes,
            "refresh_token_expire_days": self.jwt_refresh_token_expire_days
        }


# Global settings instance
_settings: Optional[Settings] = None


def load_settings(env_file: Optional[str] = None) -> Settings:
    """
    Load settings from environment

    Args:
        env_file: Optional .env file path

    Returns:
        Settings instance
    """
    global _settings

    if env_file and os.path.exists(env_file):
        _settings = Settings(_env_file=env_file)
    else:
        _settings = Settings()

    return _settings


def get_settings() -> Settings:
    """
    Get global settings instance

    Returns:
        Settings instance
    """
    global _settings

    if _settings is None:
        _settings = load_settings()

    return _settings
