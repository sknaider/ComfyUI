"""
Error Handlers
Centralized error handling for aiohttp
"""
import logging
import traceback
from aiohttp import web
from typing import Optional
from .exceptions import ComfyUIError

logger = logging.getLogger(__name__)


class ErrorHandler:
    """
    Centralized error handler for aiohttp

    Features:
    - Standardized error responses
    - Error logging with context
    - Debugging support
    - Custom error handlers
    """

    def __init__(self, debug: bool = False):
        """
        Initialize error handler

        Args:
            debug: Include stack traces in responses
        """
        self.debug = debug

    @web.middleware
    async def middleware(self, request: web.Request, handler):
        """
        Error handling middleware

        Args:
            request: HTTP request
            handler: Request handler

        Returns:
            HTTP response
        """
        try:
            return await handler(request)

        except ComfyUIError as e:
            # Custom application errors
            logger.warning(
                f"Application error: {e.error_code} - {e.message}",
                extra={
                    "error_code": e.error_code,
                    "status_code": e.status_code,
                    "details": e.details,
                    "path": request.path,
                    "method": request.method
                }
            )

            response_data = e.to_dict()

            if self.debug:
                response_data["error"]["traceback"] = traceback.format_exc()

            return web.json_response(
                response_data,
                status=e.status_code
            )

        except web.HTTPException as e:
            # aiohttp HTTP exceptions
            logger.warning(
                f"HTTP error: {e.status} - {e.reason}",
                extra={
                    "status_code": e.status,
                    "path": request.path,
                    "method": request.method
                }
            )

            return web.json_response(
                {
                    "error": {
                        "code": f"HTTP_{e.status}",
                        "message": e.reason or str(e),
                        "details": {}
                    }
                },
                status=e.status
            )

        except Exception as e:
            # Unexpected errors
            logger.error(
                f"Unexpected error: {str(e)}",
                exc_info=True,
                extra={
                    "path": request.path,
                    "method": request.method
                }
            )

            response_data = {
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred",
                    "details": {}
                }
            }

            if self.debug:
                response_data["error"]["message"] = str(e)
                response_data["error"]["traceback"] = traceback.format_exc()

            return web.json_response(response_data, status=500)


def create_error_response(
    error_code: str,
    message: str,
    status_code: int = 500,
    details: Optional[dict] = None
) -> web.Response:
    """
    Create standardized error response

    Args:
        error_code: Machine-readable error code
        message: Human-readable error message
        status_code: HTTP status code
        details: Additional error details

    Returns:
        JSON error response
    """
    return web.json_response(
        {
            "error": {
                "code": error_code,
                "message": message,
                "details": details or {}
            }
        },
        status=status_code
    )


def setup_error_handlers(app: web.Application, debug: bool = False):
    """
    Setup error handlers for aiohttp app

    Args:
        app: aiohttp Application
        debug: Enable debug mode
    """
    error_handler = ErrorHandler(debug=debug)
    app.middlewares.append(error_handler.middleware)

    logger.info(f"Error handlers configured (debug={debug})")
