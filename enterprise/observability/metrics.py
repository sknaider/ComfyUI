"""
Metrics Collector
Prometheus-compatible metrics collection
"""
import time
import logging
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from collections import defaultdict
from threading import Lock
from enum import Enum

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Metric types"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class Metric:
    """Base metric"""
    name: str
    help_text: str
    metric_type: MetricType
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class Counter(Metric):
    """Counter metric (monotonically increasing)"""
    value: float = 0.0

    def __post_init__(self):
        self.metric_type = MetricType.COUNTER

    def inc(self, amount: float = 1.0):
        """Increment counter"""
        if amount < 0:
            raise ValueError("Counter can only increase")
        self.value += amount


@dataclass
class Gauge(Metric):
    """Gauge metric (can go up or down)"""
    value: float = 0.0

    def __post_init__(self):
        self.metric_type = MetricType.GAUGE

    def set(self, value: float):
        """Set gauge value"""
        self.value = value

    def inc(self, amount: float = 1.0):
        """Increment gauge"""
        self.value += amount

    def dec(self, amount: float = 1.0):
        """Decrement gauge"""
        self.value -= amount


@dataclass
class Histogram(Metric):
    """Histogram metric (distribution of values)"""
    buckets: List[float] = field(default_factory=lambda: [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0])
    observations: List[float] = field(default_factory=list)
    sum: float = 0.0
    count: int = 0

    def __post_init__(self):
        self.metric_type = MetricType.HISTOGRAM
        self.buckets = sorted(self.buckets)

    def observe(self, value: float):
        """Record an observation"""
        self.observations.append(value)
        self.sum += value
        self.count += 1

    def get_bucket_counts(self) -> Dict[float, int]:
        """Get counts for each bucket"""
        counts = {bucket: 0 for bucket in self.buckets}
        counts["inf"] = 0

        for obs in self.observations:
            for bucket in self.buckets:
                if obs <= bucket:
                    counts[bucket] += 1
            counts["inf"] += 1

        return counts


class MetricsCollector:
    """
    Enterprise Metrics Collector

    Features:
    - Counter, Gauge, Histogram metrics
    - Labels support
    - Prometheus export format
    - Thread-safe operations
    - Performance tracking
    """

    def __init__(self, namespace: str = "comfyui"):
        """
        Initialize metrics collector

        Args:
            namespace: Metric namespace prefix
        """
        self.namespace = namespace
        self._metrics: Dict[str, Dict[str, Metric]] = defaultdict(dict)
        self._lock = Lock()

    def _get_metric_key(self, labels: Optional[Dict[str, str]] = None) -> str:
        """Generate key for labeled metric"""
        if not labels:
            return ""
        return ",".join(f"{k}={v}" for k, v in sorted(labels.items()))

    def counter(
        self,
        name: str,
        help_text: str,
        labels: Optional[Dict[str, str]] = None
    ) -> Counter:
        """
        Get or create counter metric

        Args:
            name: Metric name
            help_text: Help description
            labels: Optional labels

        Returns:
            Counter instance
        """
        full_name = f"{self.namespace}_{name}"
        key = self._get_metric_key(labels)

        with self._lock:
            if full_name not in self._metrics:
                self._metrics[full_name] = {}

            if key not in self._metrics[full_name]:
                self._metrics[full_name][key] = Counter(
                    name=full_name,
                    help_text=help_text,
                    labels=labels or {}
                )

            return self._metrics[full_name][key]

    def gauge(
        self,
        name: str,
        help_text: str,
        labels: Optional[Dict[str, str]] = None
    ) -> Gauge:
        """
        Get or create gauge metric

        Args:
            name: Metric name
            help_text: Help description
            labels: Optional labels

        Returns:
            Gauge instance
        """
        full_name = f"{self.namespace}_{name}"
        key = self._get_metric_key(labels)

        with self._lock:
            if full_name not in self._metrics:
                self._metrics[full_name] = {}

            if key not in self._metrics[full_name]:
                self._metrics[full_name][key] = Gauge(
                    name=full_name,
                    help_text=help_text,
                    labels=labels or {}
                )

            return self._metrics[full_name][key]

    def histogram(
        self,
        name: str,
        help_text: str,
        buckets: Optional[List[float]] = None,
        labels: Optional[Dict[str, str]] = None
    ) -> Histogram:
        """
        Get or create histogram metric

        Args:
            name: Metric name
            help_text: Help description
            buckets: Histogram buckets
            labels: Optional labels

        Returns:
            Histogram instance
        """
        full_name = f"{self.namespace}_{name}"
        key = self._get_metric_key(labels)

        with self._lock:
            if full_name not in self._metrics:
                self._metrics[full_name] = {}

            if key not in self._metrics[full_name]:
                histogram = Histogram(
                    name=full_name,
                    help_text=help_text,
                    labels=labels or {}
                )
                if buckets:
                    histogram.buckets = sorted(buckets)

                self._metrics[full_name][key] = histogram

            return self._metrics[full_name][key]

    def timer(
        self,
        name: str,
        help_text: str,
        labels: Optional[Dict[str, str]] = None
    ):
        """
        Context manager for timing operations

        Args:
            name: Metric name
            help_text: Help description
            labels: Optional labels

        Returns:
            Timer context manager

        Example:
            with metrics.timer("request_duration", "Request duration"):
                # Your code here
                pass
        """
        histogram = self.histogram(name, help_text, labels=labels)

        class Timer:
            def __enter__(self):
                self.start = time.time()
                return self

            def __exit__(self, *args):
                duration = time.time() - self.start
                histogram.observe(duration)

        return Timer()

    def track_in_progress(
        self,
        name: str,
        help_text: str,
        labels: Optional[Dict[str, str]] = None
    ):
        """
        Context manager for tracking in-progress operations

        Args:
            name: Metric name
            help_text: Help description
            labels: Optional labels

        Returns:
            Context manager

        Example:
            with metrics.track_in_progress("requests_in_progress", "Active requests"):
                # Your code here
                pass
        """
        gauge = self.gauge(name, help_text, labels=labels)

        class InProgressTracker:
            def __enter__(self):
                gauge.inc()
                return self

            def __exit__(self, *args):
                gauge.dec()

        return InProgressTracker()

    def export_prometheus(self) -> str:
        """
        Export metrics in Prometheus text format

        Returns:
            Prometheus-formatted metrics string
        """
        lines = []

        with self._lock:
            for metric_name, variants in self._metrics.items():
                if not variants:
                    continue

                # Get first variant for help text and type
                first_variant = next(iter(variants.values()))

                # Add HELP and TYPE
                lines.append(f"# HELP {metric_name} {first_variant.help_text}")
                lines.append(f"# TYPE {metric_name} {first_variant.metric_type.value}")

                # Add metrics
                for variant in variants.values():
                    label_str = ""
                    if variant.labels:
                        label_pairs = [f'{k}="{v}"' for k, v in variant.labels.items()]
                        label_str = "{" + ",".join(label_pairs) + "}"

                    if isinstance(variant, (Counter, Gauge)):
                        lines.append(f"{metric_name}{label_str} {variant.value}")

                    elif isinstance(variant, Histogram):
                        # Bucket counts
                        bucket_counts = variant.get_bucket_counts()
                        for bucket, count in bucket_counts.items():
                            bucket_label = f'{label_str[:-1]},le="{bucket}"}}' if label_str else f'{{le="{bucket}"}}'
                            lines.append(f"{metric_name}_bucket{bucket_label} {count}")

                        # Sum and count
                        lines.append(f"{metric_name}_sum{label_str} {variant.sum}")
                        lines.append(f"{metric_name}_count{label_str} {variant.count}")

                lines.append("")  # Empty line between metrics

        return "\n".join(lines)

    def get_summary(self) -> Dict:
        """
        Get metrics summary as dictionary

        Returns:
            Dictionary with all metrics
        """
        summary = {}

        with self._lock:
            for metric_name, variants in self._metrics.items():
                metric_data = []

                for variant in variants.values():
                    data = {
                        "type": variant.metric_type.value,
                        "labels": variant.labels,
                    }

                    if isinstance(variant, (Counter, Gauge)):
                        data["value"] = variant.value
                    elif isinstance(variant, Histogram):
                        data["count"] = variant.count
                        data["sum"] = variant.sum
                        data["buckets"] = variant.get_bucket_counts()

                    metric_data.append(data)

                summary[metric_name] = metric_data

        return summary

    def reset(self):
        """Reset all metrics"""
        with self._lock:
            self._metrics.clear()
        logger.info("Reset all metrics")


# Global metrics collector
_global_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector(namespace: str = "comfyui") -> MetricsCollector:
    """
    Get global metrics collector

    Args:
        namespace: Metric namespace

    Returns:
        MetricsCollector instance
    """
    global _global_metrics_collector

    if _global_metrics_collector is None:
        _global_metrics_collector = MetricsCollector(namespace=namespace)

    return _global_metrics_collector
