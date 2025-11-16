"""
ComfyUI Enterprise Edition - Main Entry Point
Production-ready ComfyUI with enterprise features
"""
import asyncio
import logging
import sys
import os

# Enable enterprise features before importing ComfyUI
os.environ['COMFYUI_ENTERPRISE'] = '1'

import comfy.options
comfy.options.enable_args_parsing()

from comfy.cli_args import args
from aiohttp import web
import folder_paths

# Enterprise imports
from enterprise.config import load_settings, get_settings
from enterprise.observability import (
    setup_structured_logging,
    get_logger,
    get_metrics_collector,
    get_health_manager,
    HealthCheck,
    HealthStatus
)
from enterprise.auth import JWTManager, APIKeyManager, RBACManager
from enterprise.security import RateLimiter, SecretsManager
from enterprise.errors import setup_error_handlers
from enterprise.middleware import (
    create_auth_middleware,
    create_rate_limit_middleware,
    create_audit_middleware
)
from enterprise.database import init_db_adapter
from enterprise.cache import init_cache

# Import original ComfyUI server
import server

logger = None


async def init_enterprise_components(app: web.Application, settings):
    """Initialize all enterprise components"""
    global logger

    # 1. Setup structured logging
    setup_structured_logging(
        level=getattr(logging, settings.log_level),
        format_json=(settings.log_format == "json"),
        output_file=settings.log_file
    )

    logger = get_logger(__name__)
    logger.info("Initializing ComfyUI Enterprise Edition")

    # 2. Initialize secrets manager
    secrets_manager = SecretsManager(
        encryption_key=settings.master_key,
        use_env=True
    )
    app['secrets_manager'] = secrets_manager
    logger.info("Secrets manager initialized")

    # 3. Initialize JWT manager
    jwt_manager = JWTManager(
        secret_key=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
        refresh_token_expire_days=settings.jwt_refresh_token_expire_days
    )
    app['jwt_manager'] = jwt_manager
    logger.info("JWT manager initialized")

    # 4. Initialize API key manager
    api_key_manager = APIKeyManager(key_prefix=settings.api_key_prefix)
    app['api_key_manager'] = api_key_manager
    logger.info("API key manager initialized")

    # 5. Initialize RBAC
    rbac_manager = RBACManager()
    app['rbac_manager'] = rbac_manager
    logger.info("RBAC manager initialized")

    # 6. Initialize rate limiter
    rate_limiter = RateLimiter(
        default_rate=settings.rate_limit_default,
        default_burst=settings.rate_limit_burst
    )
    app['rate_limiter'] = rate_limiter
    logger.info("Rate limiter initialized")

    # 7. Initialize database (if configured)
    if settings.database_url:
        try:
            db_adapter = await init_db_adapter(
                database_url=settings.database_url,
                pool_size=settings.database_pool_size,
                max_overflow=settings.database_max_overflow
            )
            app['db'] = db_adapter
            logger.info(f"Database initialized: {settings.database_url.split('@')[-1]}")
        except Exception as e:
            logger.warning(f"Database initialization failed: {str(e)}. Continuing without database.")

    # 8. Initialize Redis cache (if configured)
    if settings.redis_enabled and settings.redis_url:
        try:
            cache = await init_cache(
                redis_url=settings.redis_url,
                default_ttl=settings.redis_ttl
            )
            app['cache'] = cache
            logger.info("Redis cache initialized")
        except Exception as e:
            logger.warning(f"Redis initialization failed: {str(e)}. Continuing without cache.")

    # 9. Initialize metrics collector
    metrics = get_metrics_collector(namespace=settings.metrics_namespace)
    app['metrics'] = metrics
    logger.info("Metrics collector initialized")

    # 10. Initialize health check manager
    health_manager = get_health_manager()

    # Register health checks
    if 'db' in app:
        async def check_database():
            is_healthy = await app['db'].health_check()
            return HealthCheck(
                name="database",
                status=HealthStatus.HEALTHY if is_healthy else HealthStatus.UNHEALTHY,
                message="Database OK" if is_healthy else "Database unreachable"
            )
        health_manager.register_health_check("database", check_database)

    if 'cache' in app:
        async def check_redis():
            is_healthy = await app['cache'].health_check()
            return HealthCheck(
                name="redis",
                status=HealthStatus.HEALTHY if is_healthy else HealthStatus.UNHEALTHY,
                message="Redis OK" if is_healthy else "Redis unreachable"
            )
        health_manager.register_readiness_check("redis", check_redis)

    app['health_manager'] = health_manager
    logger.info("Health check manager initialized")

    logger.info("All enterprise components initialized successfully")


async def setup_enterprise_routes(app: web.Application):
    """Setup enterprise API routes"""

    # Health check endpoints
    async def health_handler(request):
        """Liveness probe"""
        health_manager = request.app['health_manager']
        result = health_manager.check_liveness()
        return web.json_response(result)

    async def readiness_handler(request):
        """Readiness probe"""
        health_manager = request.app['health_manager']
        result = health_manager.check_readiness()
        status_code = 200 if result['status'] == 'healthy' else 503
        return web.json_response(result, status=status_code)

    async def full_health_handler(request):
        """Full health check"""
        health_manager = request.app['health_manager']
        result = health_manager.check_health()
        status_code = 200 if result['status'] == 'healthy' else 503
        return web.json_response(result, status=status_code)

    # Metrics endpoint
    async def metrics_handler(request):
        """Prometheus metrics"""
        metrics = request.app['metrics']
        metrics_text = metrics.export_prometheus()
        return web.Response(text=metrics_text, content_type='text/plain')

    # System info endpoint
    async def system_info_handler(request):
        """System information"""
        health_manager = request.app['health_manager']
        info = health_manager.get_system_info()
        return web.json_response(info)

    # Auth endpoints
    async def login_handler(request):
        """Login endpoint - example implementation"""
        try:
            data = await request.json()
            email = data.get('email')
            password = data.get('password')

            # TODO: Implement actual user authentication against database
            # This is a placeholder
            if not email or not password:
                return web.json_response(
                    {'error': {'code': 'VALIDATION_ERROR', 'message': 'Email and password required'}},
                    status=400
                )

            # Create tokens
            jwt_manager = request.app['jwt_manager']
            tokens = jwt_manager.create_token_pair(
                user_id=email,
                email=email,
                roles=['user']
            )

            return web.json_response({
                'access_token': tokens.access_token,
                'refresh_token': tokens.refresh_token,
                'expires_in': tokens.expires_in,
                'token_type': tokens.token_type
            })

        except Exception as e:
            logger.error(f"Login failed: {str(e)}")
            return web.json_response(
                {'error': {'code': 'AUTHENTICATION_FAILED', 'message': str(e)}},
                status=401
            )

    async def refresh_token_handler(request):
        """Refresh token endpoint"""
        try:
            data = await request.json()
            refresh_token = data.get('refresh_token')

            if not refresh_token:
                return web.json_response(
                    {'error': {'code': 'VALIDATION_ERROR', 'message': 'Refresh token required'}},
                    status=400
                )

            jwt_manager = request.app['jwt_manager']
            tokens = jwt_manager.refresh_access_token(refresh_token)

            return web.json_response({
                'access_token': tokens.access_token,
                'refresh_token': tokens.refresh_token,
                'expires_in': tokens.expires_in,
                'token_type': tokens.token_type
            })

        except Exception as e:
            logger.error(f"Token refresh failed: {str(e)}")
            return web.json_response(
                {'error': {'code': 'AUTHENTICATION_FAILED', 'message': str(e)}},
                status=401
            )

    # Register routes
    app.router.add_get('/health', health_handler)
    app.router.add_get('/ready', readiness_handler)
    app.router.add_get('/health/full', full_health_handler)
    app.router.add_get('/metrics', metrics_handler)
    app.router.add_get('/api/system/info', system_info_handler)
    app.router.add_post('/api/auth/login', login_handler)
    app.router.add_post('/api/auth/refresh', refresh_token_handler)

    logger.info("Enterprise routes registered")


async def setup_enterprise_middleware(app: web.Application, settings):
    """Setup enterprise middleware"""

    # Setup error handlers first
    setup_error_handlers(app, debug=settings.debug)

    # Auth middleware (optional - can be enabled per route)
    if hasattr(settings, 'auth_enabled') and settings.auth_enabled:
        auth_middleware = create_auth_middleware(
            jwt_manager=app['jwt_manager'],
            api_key_manager=app['api_key_manager'],
            public_paths=['/health', '/ready', '/metrics', '/api/auth/login', '/api/auth/refresh', '/']
        )
        app.middlewares.append(auth_middleware.middleware)
        logger.info("Auth middleware enabled")

    # Rate limit middleware
    if settings.rate_limit_enabled:
        rate_limit_middleware = create_rate_limit_middleware(
            rate_limiter=app['rate_limiter'],
            identify_by='ip'
        )
        app.middlewares.append(rate_limit_middleware.middleware)
        logger.info("Rate limit middleware enabled")

    # Audit middleware
    audit_middleware = create_audit_middleware(
        log_request_body=settings.debug,
        log_response_body=settings.debug
    )
    app.middlewares.append(audit_middleware.middleware)
    logger.info("Audit middleware enabled")


async def on_startup(app):
    """Application startup handler"""
    settings = get_settings()

    # Initialize enterprise components
    await init_enterprise_components(app, settings)

    # Setup enterprise routes
    await setup_enterprise_routes(app)

    # Setup enterprise middleware
    await setup_enterprise_middleware(app, settings)

    logger.info(f"ComfyUI Enterprise Edition started successfully on {settings.host}:{settings.port}")
    logger.info(f"Environment: {settings.env}")
    logger.info(f"Health check: http://{settings.host}:{settings.port}/health")
    logger.info(f"Metrics: http://{settings.host}:{settings.port}/metrics")


async def on_shutdown(app):
    """Application shutdown handler"""
    logger.info("Shutting down ComfyUI Enterprise Edition")

    # Close database connection
    if 'db' in app:
        await app['db'].disconnect()
        logger.info("Database connection closed")

    # Close Redis connection
    if 'cache' in app:
        await app['cache'].disconnect()
        logger.info("Redis connection closed")

    logger.info("Shutdown complete")


def main():
    """Main entry point"""

    # Load settings
    settings = load_settings()

    # Print banner
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║         ComfyUI Enterprise Edition                       ║
    ║         Production-Ready AI Workflow Platform            ║
    ║                                                           ║
    ║         Environment: {:<40} ║
    ║         Debug: {:<45} ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """.format(settings.env, str(settings.debug)))

    # Import and setup original ComfyUI server
    from main import execute_prestartup_script, apply_custom_paths

    # Execute prestartup scripts
    execute_prestartup_script()

    # Apply custom paths
    apply_custom_paths()

    # Get the original server app
    app = server.app

    # Add startup/shutdown handlers
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)

    # Run server
    web.run_app(
        app,
        host=settings.host,
        port=settings.port,
        print=None  # Suppress default aiohttp startup message
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nShutdown requested by user")
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
