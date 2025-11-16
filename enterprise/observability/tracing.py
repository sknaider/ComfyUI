"""
Distributed Tracing
Simple tracing with correlation IDs and span tracking
"""
import time
import uuid
import logging
from typing import Optional, Dict, Any
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import wraps

logger = logging.getLogger(__name__)

# Context variables for distributed tracing
trace_id_var: ContextVar[Optional[str]] = ContextVar('trace_id', default=None)
span_id_var: ContextVar[Optional[str]] = ContextVar('span_id', default=None)
parent_span_id_var: ContextVar[Optional[str]] = ContextVar('parent_span_id', default=None)


@dataclass
class Span:
    """Tracing span"""
    span_id: str
    trace_id: str
    parent_span_id: Optional[str]
    operation_name: str
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    tags: Dict[str, Any] = field(default_factory=dict)
    logs: list = field(default_factory=list)

    def finish(self):
        """Finish span"""
        self.end_time = time.time()

    def duration_ms(self) -> float:
        """Get span duration in milliseconds"""
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return (time.time() - self.start_time) * 1000

    def set_tag(self, key: str, value: Any):
        """Set span tag"""
        self.tags[key] = value

    def log(self, message: str, **kwargs):
        """Log event in span"""
        self.logs.append({
            "timestamp": time.time(),
            "message": message,
            **kwargs
        })

    def to_dict(self) -> Dict:
        """Convert span to dictionary"""
        return {
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "parent_span_id": self.parent_span_id,
            "operation_name": self.operation_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms(),
            "tags": self.tags,
            "logs": self.logs
        }


class TracingManager:
    """
    Simple Distributed Tracing Manager

    Features:
    - Trace and span creation
    - Context propagation
    - Function decoration
    - Jaeger/Zipkin compatible export
    """

    def __init__(self):
        """Initialize tracing manager"""
        self._spans: Dict[str, Span] = {}

    def start_trace(self, operation_name: str, trace_id: Optional[str] = None) -> Span:
        """
        Start new trace

        Args:
            operation_name: Operation name
            trace_id: Optional trace ID (generated if not provided)

        Returns:
            Root span
        """
        if trace_id is None:
            trace_id = str(uuid.uuid4())

        trace_id_var.set(trace_id)
        span_id_var.set(None)
        parent_span_id_var.set(None)

        return self.start_span(operation_name)

    def start_span(self, operation_name: str, parent_span_id: Optional[str] = None) -> Span:
        """
        Start new span

        Args:
            operation_name: Operation name
            parent_span_id: Optional parent span ID

        Returns:
            New span
        """
        trace_id = trace_id_var.get()
        if trace_id is None:
            # No active trace, start new one
            return self.start_trace(operation_name)

        # Get current span as parent if not specified
        if parent_span_id is None:
            parent_span_id = span_id_var.get()

        # Create new span
        span_id = str(uuid.uuid4())
        span = Span(
            span_id=span_id,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            operation_name=operation_name
        )

        # Store span
        self._spans[span_id] = span

        # Update context
        span_id_var.set(span_id)
        parent_span_id_var.set(parent_span_id)

        logger.debug(f"Started span: {operation_name} (trace: {trace_id}, span: {span_id})")

        return span

    def finish_span(self, span: Span):
        """
        Finish span

        Args:
            span: Span to finish
        """
        span.finish()
        logger.debug(
            f"Finished span: {span.operation_name} "
            f"(duration: {span.duration_ms():.2f}ms)"
        )

    def get_trace_id(self) -> Optional[str]:
        """Get current trace ID"""
        return trace_id_var.get()

    def get_span_id(self) -> Optional[str]:
        """Get current span ID"""
        return span_id_var.get()

    def get_spans(self, trace_id: str) -> list:
        """
        Get all spans for a trace

        Args:
            trace_id: Trace ID

        Returns:
            List of spans
        """
        return [
            span for span in self._spans.values()
            if span.trace_id == trace_id
        ]

    def export_jaeger_format(self, trace_id: str) -> Dict:
        """
        Export trace in Jaeger format

        Args:
            trace_id: Trace ID

        Returns:
            Jaeger-formatted trace
        """
        spans = self.get_spans(trace_id)

        jaeger_spans = []
        for span in spans:
            jaeger_span = {
                "traceID": span.trace_id,
                "spanID": span.span_id,
                "operationName": span.operation_name,
                "references": [],
                "startTime": int(span.start_time * 1000000),  # microseconds
                "duration": int(span.duration_ms() * 1000),  # microseconds
                "tags": [{"key": k, "value": v} for k, v in span.tags.items()],
                "logs": span.logs
            }

            if span.parent_span_id:
                jaeger_span["references"].append({
                    "refType": "CHILD_OF",
                    "traceID": span.trace_id,
                    "spanID": span.parent_span_id
                })

            jaeger_spans.append(jaeger_span)

        return {
            "traceID": trace_id,
            "spans": jaeger_spans
        }

    def clear_old_spans(self, max_age_seconds: int = 3600):
        """
        Clear old spans from memory

        Args:
            max_age_seconds: Maximum age in seconds
        """
        now = time.time()
        old_span_ids = [
            span_id for span_id, span in self._spans.items()
            if span.end_time and (now - span.end_time) > max_age_seconds
        ]

        for span_id in old_span_ids:
            del self._spans[span_id]

        if old_span_ids:
            logger.info(f"Cleared {len(old_span_ids)} old spans")


# Global tracing manager
_global_tracing_manager: Optional[TracingManager] = None


def get_tracing_manager() -> TracingManager:
    """Get global tracing manager"""
    global _global_tracing_manager

    if _global_tracing_manager is None:
        _global_tracing_manager = TracingManager()

    return _global_tracing_manager


def get_current_trace_id() -> Optional[str]:
    """Get current trace ID from context"""
    return trace_id_var.get()


def trace_function(operation_name: Optional[str] = None):
    """
    Decorator to trace function execution

    Args:
        operation_name: Optional operation name (defaults to function name)

    Example:
        @trace_function("process_image")
        def process_image(image):
            # Your code
            pass
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracing_manager()
            op_name = operation_name or func.__name__

            span = tracer.start_span(op_name)
            span.set_tag("function", func.__name__)
            span.set_tag("module", func.__module__)

            try:
                result = func(*args, **kwargs)
                span.set_tag("status", "success")
                return result

            except Exception as e:
                span.set_tag("status", "error")
                span.set_tag("error", str(e))
                span.log("exception", error=str(e), error_type=type(e).__name__)
                raise

            finally:
                tracer.finish_span(span)

        return wrapper

    return decorator
