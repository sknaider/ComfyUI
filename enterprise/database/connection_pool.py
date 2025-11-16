"""
Database Connection Pool
Utilities for managing database connections
"""
from sqlalchemy import create_engine, Engine
from sqlalchemy.pool import QueuePool, NullPool
import logging

logger = logging.getLogger(__name__)


def create_engine_with_pool(
    database_url: str,
    pool_size: int = 10,
    max_overflow: int = 20,
    pool_timeout: int = 30,
    pool_recycle: int = 3600,
    echo: bool = False
) -> Engine:
    """
    Create SQLAlchemy engine with connection pooling

    Args:
        database_url: Database connection string
        pool_size: Pool size
        max_overflow: Max overflow connections
        pool_timeout: Pool timeout in seconds
        pool_recycle: Recycle connections after seconds
        echo: Echo SQL queries

    Returns:
        SQLAlchemy Engine
    """
    # Determine pool class based on database type
    if database_url.startswith("sqlite"):
        # SQLite doesn't support connection pooling
        poolclass = NullPool
        logger.info("Using NullPool for SQLite")
    else:
        poolclass = QueuePool
        logger.info(f"Using QueuePool (size={pool_size}, max_overflow={max_overflow})")

    engine = create_engine(
        database_url,
        poolclass=poolclass,
        pool_size=pool_size if poolclass != NullPool else 0,
        max_overflow=max_overflow if poolclass != NullPool else 0,
        pool_timeout=pool_timeout,
        pool_recycle=pool_recycle,
        echo=echo
    )

    logger.info(f"Created database engine for {database_url.split('@')[-1]}")

    return engine
