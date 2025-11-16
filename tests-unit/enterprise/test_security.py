"""
Tests for Enterprise Security Module
"""
import pytest
from enterprise.security import InputValidator, ValidationError, RateLimiter, RateLimitExceeded


class TestInputValidator:
    """Tests for Input Validator"""

    def test_validate_string(self):
        """Test string validation"""
        result = InputValidator.validate_string(
            "Hello World",
            min_length=5,
            max_length=20
        )

        assert result == "Hello World"

    def test_string_too_short(self):
        """Test string too short"""
        with pytest.raises(ValidationError):
            InputValidator.validate_string(
                "Hi",
                field_name="message",
                min_length=5
            )

    def test_string_too_long(self):
        """Test string too long"""
        with pytest.raises(ValidationError):
            InputValidator.validate_string(
                "A" * 100,
                field_name="message",
                max_length=50
            )

    def test_xss_detection(self):
        """Test XSS detection"""
        with pytest.raises(ValidationError):
            InputValidator.validate_string(
                "<script>alert('XSS')</script>",
                check_xss=True
            )

    def test_validate_email(self):
        """Test email validation"""
        result = InputValidator.validate_email("test@example.com")
        assert result == "test@example.com"

    def test_invalid_email(self):
        """Test invalid email"""
        with pytest.raises(ValidationError):
            InputValidator.validate_email("not-an-email")

    def test_validate_integer(self):
        """Test integer validation"""
        result = InputValidator.validate_integer("42", min_value=0, max_value=100)
        assert result == 42

    def test_integer_out_of_range(self):
        """Test integer out of range"""
        with pytest.raises(ValidationError):
            InputValidator.validate_integer(150, max_value=100)

    def test_validate_path(self):
        """Test path validation"""
        result = InputValidator.validate_path(
            "/tmp/test.txt",
            base_path="/tmp"
        )

        assert result.startswith("/tmp")

    def test_path_traversal(self):
        """Test path traversal detection"""
        with pytest.raises(ValidationError):
            InputValidator.validate_path("../../../etc/passwd")

    def test_validate_filename(self):
        """Test filename validation"""
        result = InputValidator.validate_filename("test.txt")
        assert result == "test.txt"

    def test_invalid_filename(self):
        """Test invalid filename"""
        with pytest.raises(ValidationError):
            InputValidator.validate_filename("../test.txt")

    def test_filename_extension(self):
        """Test filename extension validation"""
        result = InputValidator.validate_filename(
            "image.png",
            allowed_extensions=[".png", ".jpg"]
        )

        assert result == "image.png"

        with pytest.raises(ValidationError):
            InputValidator.validate_filename(
                "script.exe",
                allowed_extensions=[".png", ".jpg"]
            )


class TestRateLimiter:
    """Tests for Rate Limiter"""

    def test_token_bucket(self):
        """Test token bucket rate limiting"""
        limiter = RateLimiter(
            default_rate=10,
            algorithm="token_bucket"
        )

        # Should allow first requests
        for _ in range(10):
            allowed, _ = limiter.check_rate_limit("user123")
            assert allowed

        # Should deny next request
        allowed, retry_after = limiter.check_rate_limit("user123")
        assert not allowed
        assert retry_after is not None

    def test_sliding_window(self):
        """Test sliding window rate limiting"""
        limiter = RateLimiter(
            default_rate=5,
            algorithm="sliding_window"
        )

        # Should allow first requests
        for _ in range(5):
            allowed, _ = limiter.check_rate_limit("user123")
            assert allowed

        # Should deny next request
        allowed, retry_after = limiter.check_rate_limit("user123")
        assert not allowed

    def test_custom_limits(self):
        """Test custom rate limits"""
        limiter = RateLimiter(default_rate=10)

        limiter.set_custom_limit("premium_user", rate=100, burst=200)

        status = limiter.get_limit_status("premium_user")
        assert status["rate"] == 100

    def test_enforce_rate_limit(self):
        """Test rate limit enforcement"""
        limiter = RateLimiter(default_rate=2)

        # First two should succeed
        limiter.enforce_rate_limit("user123")
        limiter.enforce_rate_limit("user123")

        # Third should raise exception
        with pytest.raises(RateLimitExceeded):
            limiter.enforce_rate_limit("user123")

    def test_reset_limit(self):
        """Test rate limit reset"""
        limiter = RateLimiter(default_rate=1)

        limiter.enforce_rate_limit("user123")

        # Should deny
        allowed, _ = limiter.check_rate_limit("user123")
        assert not allowed

        # Reset
        limiter.reset_limit("user123")

        # Should allow again
        allowed, _ = limiter.check_rate_limit("user123")
        assert allowed
