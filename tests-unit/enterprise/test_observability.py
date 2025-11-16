"""
Tests for Enterprise Observability Module
"""
import pytest
import time
from enterprise.observability import (
    get_metrics_collector,
    get_health_manager,
    HealthCheck,
    HealthStatus
)


class TestMetricsCollector:
    """Tests for Metrics Collector"""

    def test_counter_increment(self):
        """Test counter increment"""
        metrics = get_metrics_collector(namespace="test")

        counter = metrics.counter("test_counter", "Test counter")
        counter.inc()
        counter.inc(5)

        assert counter.value == 6

    def test_gauge_set(self):
        """Test gauge set/inc/dec"""
        metrics = get_metrics_collector(namespace="test")

        gauge = metrics.gauge("test_gauge", "Test gauge")
        gauge.set(42)
        assert gauge.value == 42

        gauge.inc(8)
        assert gauge.value == 50

        gauge.dec(10)
        assert gauge.value == 40

    def test_histogram_observe(self):
        """Test histogram observations"""
        metrics = get_metrics_collector(namespace="test")

        histogram = metrics.histogram("test_histogram", "Test histogram")
        histogram.observe(0.1)
        histogram.observe(0.5)
        histogram.observe(1.0)

        assert histogram.count == 3
        assert histogram.sum == 1.6

    def test_timer_context_manager(self):
        """Test timer context manager"""
        metrics = get_metrics_collector(namespace="test")

        with metrics.timer("test_operation", "Test operation"):
            time.sleep(0.1)

        histogram = metrics.histogram("test_operation", "Test operation")
        assert histogram.count == 1
        assert histogram.sum >= 0.1

    def test_track_in_progress(self):
        """Test in-progress tracking"""
        metrics = get_metrics_collector(namespace="test")

        gauge = metrics.gauge("test_in_progress", "Test in progress")

        with metrics.track_in_progress("test_in_progress", "Test in progress"):
            assert gauge.value == 1

        assert gauge.value == 0

    def test_prometheus_export(self):
        """Test Prometheus export format"""
        metrics = get_metrics_collector(namespace="test")

        counter = metrics.counter("requests_total", "Total requests")
        counter.inc(10)

        export = metrics.export_prometheus()

        assert "test_requests_total" in export
        assert "# TYPE test_requests_total counter" in export
        assert "test_requests_total 10" in export


class TestHealthCheckManager:
    """Tests for Health Check Manager"""

    def test_liveness_check(self):
        """Test liveness check"""
        health_manager = get_health_manager()

        result = health_manager.check_liveness()

        assert result["status"] == "healthy"
        assert "uptime_seconds" in result

    def test_system_resources_check(self):
        """Test system resources check"""
        health_manager = get_health_manager()

        result = health_manager.check_health()

        assert "checks" in result
        assert len(result["checks"]) > 0

        # Find system resources check
        sys_check = next(
            (c for c in result["checks"] if c["name"] == "system_resources"),
            None
        )

        assert sys_check is not None
        assert "cpu_percent" in sys_check["metadata"]
        assert "memory_percent" in sys_check["metadata"]

    def test_custom_health_check(self):
        """Test custom health check registration"""
        health_manager = get_health_manager()

        def custom_check():
            return HealthCheck(
                name="custom",
                status=HealthStatus.HEALTHY,
                message="Custom check OK"
            )

        health_manager.register_health_check("custom", custom_check)

        result = health_manager.check_health()

        custom = next(
            (c for c in result["checks"] if c["name"] == "custom"),
            None
        )

        assert custom is not None
        assert custom["status"] == "healthy"
        assert custom["message"] == "Custom check OK"

    def test_unhealthy_check(self):
        """Test unhealthy check affects overall status"""
        health_manager = get_health_manager()

        def failing_check():
            return HealthCheck(
                name="failing",
                status=HealthStatus.UNHEALTHY,
                message="Check failed"
            )

        health_manager.register_health_check("failing", failing_check)

        result = health_manager.check_health()

        assert result["status"] == "unhealthy"

    def test_get_system_info(self):
        """Test system info retrieval"""
        health_manager = get_health_manager()

        info = health_manager.get_system_info()

        assert "cpu" in info
        assert "memory" in info
        assert "disk" in info
        assert "uptime_seconds" in info

        assert info["cpu"]["count"] > 0
        assert info["memory"]["total_gb"] > 0
