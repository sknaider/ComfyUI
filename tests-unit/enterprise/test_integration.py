"""
Integration tests for Enterprise features
"""
import pytest
from enterprise.auth import JWTManager, APIKeyManager, RBACManager, Permission
from enterprise.security import RateLimiter
from enterprise.observability import get_metrics_collector


class TestAuthIntegration:
    """Integration tests for authentication components"""

    def test_jwt_with_rbac(self):
        """Test JWT authentication with RBAC"""
        # Setup
        jwt_manager = JWTManager(secret_key="test-secret")
        rbac = RBACManager()

        # Assign role to user
        rbac.assign_role("user123", "admin")

        # Create token with roles
        user_roles = list(rbac.get_user_roles("user123"))
        token = jwt_manager.create_access_token(
            user_id="user123",
            roles=user_roles
        )

        # Verify token
        payload = jwt_manager.verify_token(token)
        assert payload["sub"] == "user123"
        assert "admin" in payload["roles"]

        # Check permissions
        assert rbac.has_permission("user123", Permission.WORKFLOW_DELETE)

    def test_api_key_with_rate_limiting(self):
        """Test API key with rate limiting"""
        # Setup
        api_key_manager = APIKeyManager()
        rate_limiter = RateLimiter(default_rate=5)

        # Generate API key
        plain_key, api_key_obj = api_key_manager.generate_api_key(
            user_id="user123",
            name="Test Key"
        )

        # Set custom rate limit
        rate_limiter.set_custom_limit(f"apikey:{api_key_obj.key_id}", rate=10, burst=20)

        # Validate key
        validated = api_key_manager.validate_api_key(plain_key)
        assert validated is not None

        # Check rate limit
        for _ in range(10):
            allowed, _ = rate_limiter.check_rate_limit(f"apikey:{api_key_obj.key_id}")
            assert allowed

        # Should hit rate limit
        allowed, retry_after = rate_limiter.check_rate_limit(f"apikey:{api_key_obj.key_id}")
        assert not allowed
        assert retry_after is not None


class TestObservabilityIntegration:
    """Integration tests for observability"""

    def test_metrics_with_auth(self):
        """Test metrics collection during auth operations"""
        metrics = get_metrics_collector(namespace="test")
        jwt_manager = JWTManager(secret_key="test-secret")

        # Track auth attempts
        auth_attempts = metrics.counter("auth_attempts_total", "Auth attempts")
        auth_success = metrics.counter("auth_success_total", "Auth success")

        # Simulate auth
        auth_attempts.inc()
        token = jwt_manager.create_access_token(user_id="user123")
        auth_success.inc()

        # Verify
        payload = jwt_manager.verify_token(token)
        assert payload is not None

        # Check metrics
        assert auth_attempts.value == 1
        assert auth_success.value == 1

    def test_end_to_end_request_flow(self):
        """Test complete request flow with all components"""
        # Setup all components
        jwt_manager = JWTManager(secret_key="test-secret")
        rbac = RBACManager()
        rate_limiter = RateLimiter(default_rate=100)
        metrics = get_metrics_collector(namespace="test")

        # Metrics
        requests_total = metrics.counter("requests_total", "Total requests")
        request_duration = metrics.histogram("request_duration", "Request duration")

        # Simulate request
        with metrics.timer("request_duration", "Request duration"):
            # 1. Authenticate
            requests_total.inc()
            user_id = "user123"

            # 2. Check rate limit
            allowed, _ = rate_limiter.check_rate_limit(user_id)
            assert allowed

            # 3. Create token if needed
            rbac.assign_role(user_id, "user")
            token = jwt_manager.create_access_token(
                user_id=user_id,
                roles=list(rbac.get_user_roles(user_id))
            )

            # 4. Verify token
            payload = jwt_manager.verify_token(token)
            assert payload["sub"] == user_id

            # 5. Check permissions
            has_perm = rbac.has_permission(user_id, Permission.WORKFLOW_READ)
            assert has_perm

        # Verify metrics
        assert requests_total.value == 1
        assert request_duration.count == 1
