"""
Custom Exceptions
Standardized exception hierarchy for ComfyUI
"""
from typing import Optional, Dict, Any


class ComfyUIError(Exception):
    """
    Base exception for all ComfyUI errors

    Attributes:
        message: Error message
        error_code: Machine-readable error code
        status_code: HTTP status code
        details: Additional error details
    """

    def __init__(
        self,
        message: str,
        error_code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary"""
        return {
            "error": {
                "code": self.error_code,
                "message": self.message,
                "details": self.details
            }
        }


class AuthenticationError(ComfyUIError):
    """Authentication failed"""

    def __init__(
        self,
        message: str = "Authentication required",
        error_code: str = "AUTHENTICATION_FAILED",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            status_code=401,
            details=details
        )


class AuthorizationError(ComfyUIError):
    """Authorization/permission denied"""

    def __init__(
        self,
        message: str = "Permission denied",
        error_code: str = "AUTHORIZATION_FAILED",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            status_code=403,
            details=details
        )


class ValidationError(ComfyUIError):
    """Input validation error"""

    def __init__(
        self,
        message: str,
        error_code: str = "VALIDATION_ERROR",
        field: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if field:
            error_details["field"] = field

        super().__init__(
            message=message,
            error_code=error_code,
            status_code=400,
            details=error_details
        )


class ResourceNotFoundError(ComfyUIError):
    """Resource not found"""

    def __init__(
        self,
        resource_type: str,
        resource_id: Optional[str] = None,
        error_code: str = "RESOURCE_NOT_FOUND",
        details: Optional[Dict[str, Any]] = None
    ):
        message = f"{resource_type} not found"
        if resource_id:
            message += f": {resource_id}"

        error_details = details or {}
        error_details["resource_type"] = resource_type
        if resource_id:
            error_details["resource_id"] = resource_id

        super().__init__(
            message=message,
            error_code=error_code,
            status_code=404,
            details=error_details
        )


class ResourceConflictError(ComfyUIError):
    """Resource conflict (e.g., duplicate)"""

    def __init__(
        self,
        message: str,
        error_code: str = "RESOURCE_CONFLICT",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            status_code=409,
            details=details
        )


class RateLimitError(ComfyUIError):
    """Rate limit exceeded"""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[float] = None,
        error_code: str = "RATE_LIMIT_EXCEEDED",
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if retry_after:
            error_details["retry_after"] = retry_after

        super().__init__(
            message=message,
            error_code=error_code,
            status_code=429,
            details=error_details
        )


class ExternalServiceError(ComfyUIError):
    """External service error"""

    def __init__(
        self,
        service_name: str,
        message: str,
        error_code: str = "EXTERNAL_SERVICE_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        error_details["service"] = service_name

        super().__init__(
            message=f"{service_name}: {message}",
            error_code=error_code,
            status_code=502,
            details=error_details
        )


class ConfigurationError(ComfyUIError):
    """Configuration error"""

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        error_code: str = "CONFIGURATION_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if config_key:
            error_details["config_key"] = config_key

        super().__init__(
            message=message,
            error_code=error_code,
            status_code=500,
            details=error_details
        )


class WorkflowExecutionError(ComfyUIError):
    """Workflow execution error"""

    def __init__(
        self,
        message: str,
        workflow_id: Optional[str] = None,
        node_id: Optional[str] = None,
        error_code: str = "WORKFLOW_EXECUTION_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if workflow_id:
            error_details["workflow_id"] = workflow_id
        if node_id:
            error_details["node_id"] = node_id

        super().__init__(
            message=message,
            error_code=error_code,
            status_code=500,
            details=error_details
        )


class ModelLoadError(ComfyUIError):
    """Model loading error"""

    def __init__(
        self,
        model_name: str,
        message: str,
        error_code: str = "MODEL_LOAD_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        error_details["model_name"] = model_name

        super().__init__(
            message=f"Failed to load model '{model_name}': {message}",
            error_code=error_code,
            status_code=500,
            details=error_details
        )
