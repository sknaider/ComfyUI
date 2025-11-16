"""
Health Check Manager
Kubernetes-compatible health and readiness checks
"""
import logging
import time
import psutil
from enum import Enum
from typing import Dict, Callable, Optional, List
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Health check status"""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


@dataclass
class HealthCheck:
    """Health check result"""
    name: str
    status: HealthStatus
    message: Optional[str] = None
    timestamp: float = 0.0
    duration_ms: float = 0.0
    metadata: Dict = None

    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()
        if self.metadata is None:
            self.metadata = {}

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "name": self.name,
            "status": self.status.value,
            "message": self.message,
            "timestamp": datetime.fromtimestamp(self.timestamp).isoformat(),
            "duration_ms": round(self.duration_ms, 2),
            "metadata": self.metadata
        }


class HealthCheckManager:
    """
    Enterprise Health Check Manager

    Features:
    - Liveness checks (is the app running?)
    - Readiness checks (can the app serve traffic?)
    - Custom health checks
    - System resource monitoring
    - Dependency health checks
    """

    def __init__(self):
        """Initialize health check manager"""
        self._health_checks: Dict[str, Callable[[], HealthCheck]] = {}
        self._readiness_checks: Dict[str, Callable[[], HealthCheck]] = {}
        self._startup_time = time.time()

    def register_health_check(self, name: str, check_func: Callable[[], HealthCheck]):
        """
        Register health check

        Args:
            name: Check name
            check_func: Function that returns HealthCheck
        """
        self._health_checks[name] = check_func
        logger.info(f"Registered health check: {name}")

    def register_readiness_check(self, name: str, check_func: Callable[[], HealthCheck]):
        """
        Register readiness check

        Args:
            name: Check name
            check_func: Function that returns HealthCheck
        """
        self._readiness_checks[name] = check_func
        logger.info(f"Registered readiness check: {name}")

    def check_health(self) -> Dict:
        """
        Run all health checks

        Returns:
            Dictionary with health check results
        """
        results = []
        overall_status = HealthStatus.HEALTHY

        # Run all health checks
        for name, check_func in self._health_checks.items():
            try:
                start = time.time()
                result = check_func()
                result.duration_ms = (time.time() - start) * 1000

                results.append(result)

                # Update overall status
                if result.status == HealthStatus.UNHEALTHY:
                    overall_status = HealthStatus.UNHEALTHY
                elif result.status == HealthStatus.DEGRADED and overall_status != HealthStatus.UNHEALTHY:
                    overall_status = HealthStatus.DEGRADED

            except Exception as e:
                logger.error(f"Health check '{name}' failed: {str(e)}")
                results.append(HealthCheck(
                    name=name,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Check failed: {str(e)}"
                ))
                overall_status = HealthStatus.UNHEALTHY

        # System checks
        system_check = self._check_system_resources()
        results.append(system_check)

        if system_check.status == HealthStatus.UNHEALTHY:
            overall_status = HealthStatus.UNHEALTHY
        elif system_check.status == HealthStatus.DEGRADED and overall_status != HealthStatus.UNHEALTHY:
            overall_status = HealthStatus.DEGRADED

        return {
            "status": overall_status.value,
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": int(time.time() - self._startup_time),
            "checks": [check.to_dict() for check in results]
        }

    def check_readiness(self) -> Dict:
        """
        Run all readiness checks

        Returns:
            Dictionary with readiness check results
        """
        results = []
        overall_status = HealthStatus.HEALTHY

        # Run all readiness checks
        for name, check_func in self._readiness_checks.items():
            try:
                start = time.time()
                result = check_func()
                result.duration_ms = (time.time() - start) * 1000

                results.append(result)

                if result.status != HealthStatus.HEALTHY:
                    overall_status = result.status

            except Exception as e:
                logger.error(f"Readiness check '{name}' failed: {str(e)}")
                results.append(HealthCheck(
                    name=name,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Check failed: {str(e)}"
                ))
                overall_status = HealthStatus.UNHEALTHY

        return {
            "status": overall_status.value,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": [check.to_dict() for check in results]
        }

    def check_liveness(self) -> Dict:
        """
        Simple liveness check

        Returns:
            Dictionary indicating app is alive
        """
        return {
            "status": HealthStatus.HEALTHY.value,
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": int(time.time() - self._startup_time)
        }

    def _check_system_resources(self) -> HealthCheck:
        """
        Check system resource usage

        Returns:
            HealthCheck with system resource status
        """
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=0.1)

            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent

            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent

            # Determine status
            status = HealthStatus.HEALTHY
            warnings = []

            if cpu_percent > 90:
                status = HealthStatus.DEGRADED
                warnings.append(f"High CPU usage: {cpu_percent}%")
            elif cpu_percent > 95:
                status = HealthStatus.UNHEALTHY
                warnings.append(f"Critical CPU usage: {cpu_percent}%")

            if memory_percent > 85:
                status = HealthStatus.DEGRADED
                warnings.append(f"High memory usage: {memory_percent}%")
            elif memory_percent > 95:
                status = HealthStatus.UNHEALTHY
                warnings.append(f"Critical memory usage: {memory_percent}%")

            if disk_percent > 85:
                status = HealthStatus.DEGRADED
                warnings.append(f"High disk usage: {disk_percent}%")
            elif disk_percent > 95:
                status = HealthStatus.UNHEALTHY
                warnings.append(f"Critical disk usage: {disk_percent}%")

            message = "; ".join(warnings) if warnings else "System resources OK"

            return HealthCheck(
                name="system_resources",
                status=status,
                message=message,
                metadata={
                    "cpu_percent": round(cpu_percent, 1),
                    "memory_percent": round(memory_percent, 1),
                    "memory_available_mb": round(memory.available / 1024 / 1024, 1),
                    "disk_percent": round(disk_percent, 1),
                    "disk_free_gb": round(disk.free / 1024 / 1024 / 1024, 1)
                }
            )

        except Exception as e:
            logger.error(f"System resource check failed: {str(e)}")
            return HealthCheck(
                name="system_resources",
                status=HealthStatus.UNKNOWN,
                message=f"Check failed: {str(e)}"
            )

    def get_system_info(self) -> Dict:
        """
        Get detailed system information

        Returns:
            Dictionary with system info
        """
        try:
            cpu_count = psutil.cpu_count()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            return {
                "cpu": {
                    "count": cpu_count,
                    "percent": round(psutil.cpu_percent(interval=0.1), 1),
                    "per_cpu": [round(p, 1) for p in psutil.cpu_percent(interval=0.1, percpu=True)]
                },
                "memory": {
                    "total_gb": round(memory.total / 1024 / 1024 / 1024, 2),
                    "available_gb": round(memory.available / 1024 / 1024 / 1024, 2),
                    "percent": round(memory.percent, 1),
                    "used_gb": round(memory.used / 1024 / 1024 / 1024, 2)
                },
                "disk": {
                    "total_gb": round(disk.total / 1024 / 1024 / 1024, 2),
                    "free_gb": round(disk.free / 1024 / 1024 / 1024, 2),
                    "percent": round(disk.percent, 1)
                },
                "uptime_seconds": int(time.time() - self._startup_time)
            }

        except Exception as e:
            logger.error(f"Failed to get system info: {str(e)}")
            return {"error": str(e)}


# Pre-defined health checks

def create_database_health_check(db_connection_func: Callable) -> Callable[[], HealthCheck]:
    """
    Create database health check

    Args:
        db_connection_func: Function to test database connection

    Returns:
        Health check function
    """
    def check() -> HealthCheck:
        try:
            db_connection_func()
            return HealthCheck(
                name="database",
                status=HealthStatus.HEALTHY,
                message="Database connection OK"
            )
        except Exception as e:
            return HealthCheck(
                name="database",
                status=HealthStatus.UNHEALTHY,
                message=f"Database connection failed: {str(e)}"
            )

    return check


def create_redis_health_check(redis_client) -> Callable[[], HealthCheck]:
    """
    Create Redis health check

    Args:
        redis_client: Redis client instance

    Returns:
        Health check function
    """
    def check() -> HealthCheck:
        try:
            redis_client.ping()
            return HealthCheck(
                name="redis",
                status=HealthStatus.HEALTHY,
                message="Redis connection OK"
            )
        except Exception as e:
            return HealthCheck(
                name="redis",
                status=HealthStatus.UNHEALTHY,
                message=f"Redis connection failed: {str(e)}"
            )

    return check


# Global health check manager
_global_health_manager: Optional[HealthCheckManager] = None


def get_health_manager() -> HealthCheckManager:
    """Get global health check manager"""
    global _global_health_manager

    if _global_health_manager is None:
        _global_health_manager = HealthCheckManager()

    return _global_health_manager
