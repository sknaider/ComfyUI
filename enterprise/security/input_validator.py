"""
Input Validator
Comprehensive input validation and sanitization
"""
import re
import os
from typing import Any, Optional, List, Dict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Input validation error"""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(f"{field}: {message}" if field else message)


class InputValidator:
    """
    Enterprise Input Validator

    Features:
    - Path traversal prevention
    - SQL injection prevention
    - XSS prevention
    - Command injection prevention
    - File extension validation
    - Size limits enforcement
    - Pattern matching
    """

    # Security patterns
    PATH_TRAVERSAL_PATTERN = re.compile(r'\.\.[/\\]')
    SQL_INJECTION_PATTERN = re.compile(r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b|--|;|'|\"|\bOR\b.*=.*|\/\*|\*\/)", re.IGNORECASE)
    XSS_PATTERN = re.compile(r'<script[^>]*>.*?</script>|javascript:|onerror=|onload=', re.IGNORECASE)
    COMMAND_INJECTION_PATTERN = re.compile(r'[;&|`$()]')

    # Safe filename pattern (alphanumeric, dash, underscore, dot)
    SAFE_FILENAME_PATTERN = re.compile(r'^[a-zA-Z0-9_\-\.]+$')

    @staticmethod
    def validate_path(
        path: str,
        base_path: Optional[str] = None,
        must_exist: bool = False,
        must_be_file: bool = False,
        must_be_dir: bool = False
    ) -> str:
        """
        Validate file path for security issues

        Args:
            path: Path to validate
            base_path: Required base path (prevents traversal)
            must_exist: Path must exist
            must_be_file: Path must be a file
            must_be_dir: Path must be a directory

        Returns:
            Validated absolute path

        Raises:
            ValidationError: If validation fails
        """
        # Check for path traversal
        if InputValidator.PATH_TRAVERSAL_PATTERN.search(path):
            raise ValidationError("Path traversal detected", field="path")

        # Normalize path
        try:
            normalized_path = os.path.abspath(os.path.normpath(path))
        except Exception as e:
            raise ValidationError(f"Invalid path: {str(e)}", field="path")

        # Check base path restriction
        if base_path:
            base_path = os.path.abspath(os.path.normpath(base_path))
            if not normalized_path.startswith(base_path):
                raise ValidationError(
                    f"Path must be within {base_path}",
                    field="path"
                )

        # Check existence
        if must_exist and not os.path.exists(normalized_path):
            raise ValidationError("Path does not exist", field="path")

        # Check file type
        if must_be_file and not os.path.isfile(normalized_path):
            raise ValidationError("Path must be a file", field="path")

        if must_be_dir and not os.path.isdir(normalized_path):
            raise ValidationError("Path must be a directory", field="path")

        return normalized_path

    @staticmethod
    def validate_filename(
        filename: str,
        allowed_extensions: Optional[List[str]] = None,
        max_length: int = 255,
        strict: bool = True
    ) -> str:
        """
        Validate filename

        Args:
            filename: Filename to validate
            allowed_extensions: List of allowed extensions (e.g., ['.jpg', '.png'])
            max_length: Maximum filename length
            strict: Use strict alphanumeric validation

        Returns:
            Validated filename

        Raises:
            ValidationError: If validation fails
        """
        if not filename:
            raise ValidationError("Filename cannot be empty", field="filename")

        # Check length
        if len(filename) > max_length:
            raise ValidationError(
                f"Filename too long (max {max_length} characters)",
                field="filename"
            )

        # Check for path traversal
        if '..' in filename or '/' in filename or '\\' in filename:
            raise ValidationError("Invalid characters in filename", field="filename")

        # Strict validation
        if strict and not InputValidator.SAFE_FILENAME_PATTERN.match(filename):
            raise ValidationError(
                "Filename must contain only alphanumeric characters, dash, underscore, and dot",
                field="filename"
            )

        # Check extension
        if allowed_extensions:
            file_ext = Path(filename).suffix.lower()
            allowed_extensions = [ext.lower() for ext in allowed_extensions]

            if file_ext not in allowed_extensions:
                raise ValidationError(
                    f"File extension must be one of: {', '.join(allowed_extensions)}",
                    field="filename"
                )

        return filename

    @staticmethod
    def validate_string(
        value: str,
        field_name: str = "input",
        min_length: Optional[int] = None,
        max_length: Optional[int] = None,
        pattern: Optional[re.Pattern] = None,
        check_xss: bool = True,
        check_sql: bool = False
    ) -> str:
        """
        Validate string input

        Args:
            value: String to validate
            field_name: Field name for error messages
            min_length: Minimum length
            max_length: Maximum length
            pattern: Regex pattern to match
            check_xss: Check for XSS attacks
            check_sql: Check for SQL injection

        Returns:
            Validated string

        Raises:
            ValidationError: If validation fails
        """
        if not isinstance(value, str):
            raise ValidationError("Must be a string", field=field_name)

        # Length checks
        if min_length and len(value) < min_length:
            raise ValidationError(
                f"Must be at least {min_length} characters",
                field=field_name
            )

        if max_length and len(value) > max_length:
            raise ValidationError(
                f"Must be at most {max_length} characters",
                field=field_name
            )

        # XSS check
        if check_xss and InputValidator.XSS_PATTERN.search(value):
            raise ValidationError("Potential XSS attack detected", field=field_name)

        # SQL injection check
        if check_sql and InputValidator.SQL_INJECTION_PATTERN.search(value):
            raise ValidationError("Potential SQL injection detected", field=field_name)

        # Pattern match
        if pattern and not pattern.match(value):
            raise ValidationError("Does not match required pattern", field=field_name)

        return value

    @staticmethod
    def validate_integer(
        value: Any,
        field_name: str = "input",
        min_value: Optional[int] = None,
        max_value: Optional[int] = None
    ) -> int:
        """
        Validate integer input

        Args:
            value: Value to validate
            field_name: Field name for error messages
            min_value: Minimum value
            max_value: Maximum value

        Returns:
            Validated integer

        Raises:
            ValidationError: If validation fails
        """
        try:
            int_value = int(value)
        except (TypeError, ValueError):
            raise ValidationError("Must be an integer", field=field_name)

        if min_value is not None and int_value < min_value:
            raise ValidationError(
                f"Must be at least {min_value}",
                field=field_name
            )

        if max_value is not None and int_value > max_value:
            raise ValidationError(
                f"Must be at most {max_value}",
                field=field_name
            )

        return int_value

    @staticmethod
    def validate_float(
        value: Any,
        field_name: str = "input",
        min_value: Optional[float] = None,
        max_value: Optional[float] = None
    ) -> float:
        """
        Validate float input

        Args:
            value: Value to validate
            field_name: Field name for error messages
            min_value: Minimum value
            max_value: Maximum value

        Returns:
            Validated float

        Raises:
            ValidationError: If validation fails
        """
        try:
            float_value = float(value)
        except (TypeError, ValueError):
            raise ValidationError("Must be a number", field=field_name)

        if min_value is not None and float_value < min_value:
            raise ValidationError(
                f"Must be at least {min_value}",
                field=field_name
            )

        if max_value is not None and float_value > max_value:
            raise ValidationError(
                f"Must be at most {max_value}",
                field=field_name
            )

        return float_value

    @staticmethod
    def validate_email(email: str, field_name: str = "email") -> str:
        """
        Validate email address

        Args:
            email: Email to validate
            field_name: Field name for error messages

        Returns:
            Validated email

        Raises:
            ValidationError: If validation fails
        """
        email_pattern = re.compile(
            r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        )

        if not email_pattern.match(email):
            raise ValidationError("Invalid email format", field=field_name)

        return email.lower()

    @staticmethod
    def validate_url(
        url: str,
        field_name: str = "url",
        allowed_schemes: Optional[List[str]] = None
    ) -> str:
        """
        Validate URL

        Args:
            url: URL to validate
            field_name: Field name for error messages
            allowed_schemes: List of allowed schemes (e.g., ['http', 'https'])

        Returns:
            Validated URL

        Raises:
            ValidationError: If validation fails
        """
        from urllib.parse import urlparse

        try:
            parsed = urlparse(url)
        except Exception:
            raise ValidationError("Invalid URL format", field=field_name)

        if not parsed.scheme or not parsed.netloc:
            raise ValidationError("Invalid URL format", field=field_name)

        if allowed_schemes and parsed.scheme not in allowed_schemes:
            raise ValidationError(
                f"URL scheme must be one of: {', '.join(allowed_schemes)}",
                field=field_name
            )

        return url

    @staticmethod
    def sanitize_html(html: str) -> str:
        """
        Sanitize HTML content (basic XSS prevention)

        Args:
            html: HTML to sanitize

        Returns:
            Sanitized HTML
        """
        # Remove script tags
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.IGNORECASE | re.DOTALL)

        # Remove event handlers
        html = re.sub(r'on\w+\s*=\s*["\'][^"\']*["\']', '', html, flags=re.IGNORECASE)

        # Remove javascript: URLs
        html = re.sub(r'javascript:', '', html, flags=re.IGNORECASE)

        return html

    @staticmethod
    def validate_dict(
        data: Any,
        field_name: str = "data",
        required_keys: Optional[List[str]] = None,
        allowed_keys: Optional[List[str]] = None
    ) -> Dict:
        """
        Validate dictionary input

        Args:
            data: Data to validate
            field_name: Field name for error messages
            required_keys: Keys that must be present
            allowed_keys: Only these keys are allowed (if specified)

        Returns:
            Validated dictionary

        Raises:
            ValidationError: If validation fails
        """
        if not isinstance(data, dict):
            raise ValidationError("Must be an object/dictionary", field=field_name)

        # Check required keys
        if required_keys:
            missing_keys = set(required_keys) - set(data.keys())
            if missing_keys:
                raise ValidationError(
                    f"Missing required keys: {', '.join(missing_keys)}",
                    field=field_name
                )

        # Check allowed keys
        if allowed_keys:
            extra_keys = set(data.keys()) - set(allowed_keys)
            if extra_keys:
                raise ValidationError(
                    f"Unexpected keys: {', '.join(extra_keys)}",
                    field=field_name
                )

        return data
