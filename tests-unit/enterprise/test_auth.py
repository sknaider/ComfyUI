"""
Tests for Enterprise Authentication Module
"""
import pytest
from datetime import datetime, timedelta
from enterprise.auth import JWTManager, APIKeyManager, RBACManager, Permission


class TestJWTManager:
    """Tests for JWT Manager"""

    def test_create_access_token(self):
        """Test access token creation"""
        jwt_manager = JWTManager(secret_key="test-secret")

        token = jwt_manager.create_access_token(
            user_id="user123",
            email="test@example.com",
            roles=["admin"]
        )

        assert isinstance(token, str)
        assert len(token) > 0

    def test_verify_access_token(self):
        """Test access token verification"""
        jwt_manager = JWTManager(secret_key="test-secret")

        token = jwt_manager.create_access_token(user_id="user123")
        payload = jwt_manager.verify_token(token, token_type="access")

        assert payload["sub"] == "user123"
        assert payload["type"] == "access"

    def test_create_token_pair(self):
        """Test token pair creation"""
        jwt_manager = JWTManager(secret_key="test-secret")

        token_pair = jwt_manager.create_token_pair(
            user_id="user123",
            email="test@example.com"
        )

        assert token_pair.access_token
        assert token_pair.refresh_token
        assert token_pair.expires_in > 0

    def test_refresh_access_token(self):
        """Test access token refresh"""
        jwt_manager = JWTManager(secret_key="test-secret")

        initial_pair = jwt_manager.create_token_pair(user_id="user123")
        new_pair = jwt_manager.refresh_access_token(initial_pair.refresh_token)

        assert new_pair.access_token != initial_pair.access_token
        assert new_pair.refresh_token != initial_pair.refresh_token

    def test_revoke_token(self):
        """Test token revocation"""
        jwt_manager = JWTManager(secret_key="test-secret")

        token_pair = jwt_manager.create_token_pair(user_id="user123")
        jwt_manager.revoke_token(token_pair.refresh_token)

        with pytest.raises(ValueError, match="revoked"):
            jwt_manager.verify_token(token_pair.refresh_token, token_type="refresh")


class TestAPIKeyManager:
    """Tests for API Key Manager"""

    def test_generate_api_key(self):
        """Test API key generation"""
        manager = APIKeyManager(key_prefix="test")

        plain_key, api_key = manager.generate_api_key(
            user_id="user123",
            name="Test Key"
        )

        assert plain_key.startswith("test_")
        assert api_key.user_id == "user123"
        assert api_key.name == "Test Key"
        assert api_key.is_active

    def test_validate_api_key(self):
        """Test API key validation"""
        manager = APIKeyManager()

        plain_key, _ = manager.generate_api_key(
            user_id="user123",
            name="Test Key"
        )

        api_key = manager.validate_api_key(plain_key)

        assert api_key is not None
        assert api_key.user_id == "user123"

    def test_invalid_api_key(self):
        """Test invalid API key"""
        manager = APIKeyManager()

        api_key = manager.validate_api_key("invalid_key")

        assert api_key is None

    def test_revoke_api_key(self):
        """Test API key revocation"""
        manager = APIKeyManager()

        plain_key, api_key_obj = manager.generate_api_key(
            user_id="user123",
            name="Test Key"
        )

        manager.revoke_api_key(api_key_obj.key_id)

        validated = manager.validate_api_key(plain_key)
        assert validated is None

    def test_rotate_api_key(self):
        """Test API key rotation"""
        manager = APIKeyManager()

        plain_key1, api_key1 = manager.generate_api_key(
            user_id="user123",
            name="Test Key"
        )

        result = manager.rotate_api_key(api_key1.key_id)

        assert result is not None
        plain_key2, api_key2 = result

        assert plain_key2 != plain_key1
        assert api_key2.key_id != api_key1.key_id

        # Old key still valid during grace period
        assert manager.validate_api_key(plain_key1) is not None
        # New key also valid
        assert manager.validate_api_key(plain_key2) is not None


class TestRBACManager:
    """Tests for RBAC Manager"""

    def test_predefined_roles(self):
        """Test predefined roles creation"""
        rbac = RBACManager()

        assert rbac.get_role("admin") is not None
        assert rbac.get_role("user") is not None
        assert rbac.get_role("viewer") is not None
        assert rbac.get_role("api") is not None

    def test_create_custom_role(self):
        """Test custom role creation"""
        rbac = RBACManager()

        role = rbac.create_role(
            name="custom",
            description="Custom role",
            permissions={Permission.WORKFLOW_READ, Permission.MODEL_READ}
        )

        assert role.name == "custom"
        assert len(role.permissions) == 2

    def test_assign_role(self):
        """Test role assignment"""
        rbac = RBACManager()

        rbac.assign_role("user123", "admin")
        roles = rbac.get_user_roles("user123")

        assert "admin" in roles

    def test_get_user_permissions(self):
        """Test getting user permissions"""
        rbac = RBACManager()

        rbac.assign_role("user123", "admin")
        permissions = rbac.get_user_permissions("user123")

        # Admin has all permissions
        assert Permission.WORKFLOW_DELETE in permissions
        assert Permission.USER_WRITE in permissions

    def test_has_permission(self):
        """Test permission checking"""
        rbac = RBACManager()

        rbac.assign_role("user123", "viewer")

        assert rbac.has_permission("user123", Permission.WORKFLOW_READ)
        assert not rbac.has_permission("user123", Permission.WORKFLOW_DELETE)

    def test_revoke_role(self):
        """Test role revocation"""
        rbac = RBACManager()

        rbac.assign_role("user123", "admin")
        rbac.revoke_role("user123", "admin")

        roles = rbac.get_user_roles("user123")
        assert "admin" not in roles

    def test_role_inheritance(self):
        """Test role inheritance"""
        rbac = RBACManager()

        # User role inherits from viewer
        rbac.assign_role("user123", "user")
        permissions = rbac.get_user_permissions("user123")

        # Should have user permissions
        assert Permission.WORKFLOW_WRITE in permissions
        # And inherited viewer permissions
        assert Permission.WORKFLOW_READ in permissions
