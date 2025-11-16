"""
PostgreSQL Database Adapter
SQLAlchemy-based adapter with async support
"""
import logging
from typing import Optional, Any, Dict
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine, AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

logger = logging.getLogger(__name__)


class PostgreSQLAdapter:
    """
    PostgreSQL database adapter with async support

    Features:
    - Connection pooling
    - Async operations
    - Transaction management
    - Health checking
    """

    def __init__(
        self,
        database_url: str,
        pool_size: int = 10,
        max_overflow: int = 20,
        echo: bool = False
    ):
        """
        Initialize PostgreSQL adapter

        Args:
            database_url: Database connection string
            pool_size: Connection pool size
            max_overflow: Max overflow connections
            echo: Echo SQL queries
        """
        self.database_url = database_url
        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.echo = echo

        self._engine: Optional[AsyncEngine] = None
        self._session_factory: Optional[async_sessionmaker] = None

    async def connect(self):
        """Create database engine and session factory"""
        if self._engine is not None:
            logger.warning("Already connected to database")
            return

        # Convert URL to async if needed
        if self.database_url.startswith("sqlite"):
            # SQLite with aiosqlite
            async_url = self.database_url.replace("sqlite://", "sqlite+aiosqlite://")
            poolclass = NullPool
        elif self.database_url.startswith("postgresql"):
            # PostgreSQL with asyncpg
            async_url = self.database_url.replace("postgresql://", "postgresql+asyncpg://")
            poolclass = QueuePool
        else:
            async_url = self.database_url
            poolclass = QueuePool

        # Create async engine
        self._engine = create_async_engine(
            async_url,
            poolclass=poolclass,
            pool_size=self.pool_size if poolclass != NullPool else 0,
            max_overflow=self.max_overflow if poolclass != NullPool else 0,
            echo=self.echo
        )

        # Create session factory
        self._session_factory = async_sessionmaker(
            self._engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

        logger.info(f"Connected to database: {async_url.split('@')[-1]}")  # Hide credentials

    async def disconnect(self):
        """Close database connections"""
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("Disconnected from database")

    def get_session(self) -> AsyncSession:
        """
        Get database session

        Returns:
            AsyncSession instance
        """
        if self._session_factory is None:
            raise RuntimeError("Database not connected. Call connect() first.")

        return self._session_factory()

    async def health_check(self) -> bool:
        """
        Check database health

        Returns:
            True if database is healthy
        """
        try:
            async with self.get_session() as session:
                await session.execute("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            return False

    @property
    def is_connected(self) -> bool:
        """Check if connected to database"""
        return self._engine is not None


# Global database adapter
_global_db_adapter: Optional[PostgreSQLAdapter] = None


def get_db_adapter() -> PostgreSQLAdapter:
    """Get global database adapter"""
    global _global_db_adapter

    if _global_db_adapter is None:
        raise RuntimeError("Database adapter not initialized")

    return _global_db_adapter


async def init_db_adapter(
    database_url: str,
    pool_size: int = 10,
    max_overflow: int = 20
) -> PostgreSQLAdapter:
    """Initialize global database adapter"""
    global _global_db_adapter

    _global_db_adapter = PostgreSQLAdapter(
        database_url=database_url,
        pool_size=pool_size,
        max_overflow=max_overflow
    )

    await _global_db_adapter.connect()

    return _global_db_adapter
