"""
Structured Logger
JSON-based structured logging with context and correlation IDs
"""
import json
import logging
import sys
from datetime import datetime
from typing import Dict, Any, Optional
from contextvars import ContextVar
import traceback as tb

# Context variables for correlation
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
user_id_var: ContextVar[Optional[str]] = ContextVar('user_id', default=None)


class StructuredFormatter(logging.Formatter):
    """
    JSON structured log formatter

    Output format:
    {
        "timestamp": "2024-01-01T12:00:00.000Z",
        "level": "INFO",
        "logger": "comfyui.server",
        "message": "Request processed",
        "request_id": "abc-123",
        "user_id": "user-456",
        "extra": {...}
    }
    """

    def __init__(
        self,
        include_exc_info: bool = True,
        include_context: bool = True
    ):
        """
        Initialize formatter

        Args:
            include_exc_info: Include exception traceback
            include_context: Include correlation IDs
        """
        super().__init__()
        self.include_exc_info = include_exc_info
        self.include_context = include_context

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""

        # Base log structure
        log_data = {
            "timestamp": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add context if available
        if self.include_context:
            request_id = request_id_var.get()
            if request_id:
                log_data["request_id"] = request_id

            user_id = user_id_var.get()
            if user_id:
                log_data["user_id"] = user_id

        # Add file location
        log_data["file"] = f"{record.filename}:{record.lineno}"
        log_data["function"] = record.funcName

        # Add process/thread info
        log_data["process_id"] = record.process
        log_data["thread_id"] = record.thread

        # Add exception info if present
        if record.exc_info and self.include_exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": tb.format_exception(*record.exc_info)
            }

        # Add extra fields
        extra_fields = {}
        for key, value in record.__dict__.items():
            if key not in [
                'name', 'msg', 'args', 'created', 'filename', 'funcName',
                'levelname', 'lineno', 'module', 'msecs', 'message',
                'pathname', 'process', 'processName', 'relativeCreated',
                'thread', 'threadName', 'exc_info', 'exc_text', 'stack_info',
                'levelno'
            ]:
                try:
                    # Ensure value is JSON serializable
                    json.dumps(value)
                    extra_fields[key] = value
                except (TypeError, ValueError):
                    extra_fields[key] = str(value)

        if extra_fields:
            log_data["extra"] = extra_fields

        return json.dumps(log_data)


class StructuredLogger:
    """
    Enhanced logger with structured logging capabilities

    Features:
    - JSON output
    - Correlation IDs
    - Performance tracking
    - Custom context
    """

    def __init__(self, name: str, level: int = logging.INFO):
        """
        Initialize structured logger

        Args:
            name: Logger name
            level: Logging level
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)

    def debug(self, message: str, **kwargs):
        """Log debug message with extra fields"""
        self.logger.debug(message, extra=kwargs)

    def info(self, message: str, **kwargs):
        """Log info message with extra fields"""
        self.logger.info(message, extra=kwargs)

    def warning(self, message: str, **kwargs):
        """Log warning message with extra fields"""
        self.logger.warning(message, extra=kwargs)

    def error(self, message: str, exc_info: bool = False, **kwargs):
        """Log error message with extra fields"""
        self.logger.error(message, exc_info=exc_info, extra=kwargs)

    def critical(self, message: str, exc_info: bool = False, **kwargs):
        """Log critical message with extra fields"""
        self.logger.critical(message, exc_info=exc_info, extra=kwargs)

    def set_request_id(self, request_id: str):
        """Set request ID for correlation"""
        request_id_var.set(request_id)

    def set_user_id(self, user_id: str):
        """Set user ID for correlation"""
        user_id_var.set(user_id)

    def clear_context(self):
        """Clear correlation context"""
        request_id_var.set(None)
        user_id_var.set(None)


def setup_structured_logging(
    level: int = logging.INFO,
    format_json: bool = True,
    output_file: Optional[str] = None
) -> None:
    """
    Setup structured logging for the application

    Args:
        level: Root logging level
        format_json: Use JSON formatting
        output_file: Optional log file path
    """
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers
    root_logger.handlers.clear()

    # Create formatter
    if format_json:
        formatter = StructuredFormatter()
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler if specified
    if output_file:
        file_handler = logging.FileHandler(output_file)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Suppress noisy loggers
    logging.getLogger('aiohttp').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)


def get_logger(name: str) -> StructuredLogger:
    """
    Get structured logger instance

    Args:
        name: Logger name

    Returns:
        StructuredLogger instance
    """
    return StructuredLogger(name)
