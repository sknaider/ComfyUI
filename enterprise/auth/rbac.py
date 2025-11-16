"""
Role-Based Access Control (RBAC)
Manages permissions, roles, and access control
"""
from enum import Enum
from typing import Set, Dict, List, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


class Permission(Enum):
    """System permissions"""
    # Workflow permissions
    WORKFLOW_READ = "workflow:read"
    WORKFLOW_WRITE = "workflow:write"
    WORKFLOW_EXECUTE = "workflow:execute"
    WORKFLOW_DELETE = "workflow:delete"

    # Model permissions
    MODEL_READ = "model:read"
    MODEL_WRITE = "model:write"
    MODEL_DELETE = "model:delete"

    # User management
    USER_READ = "user:read"
    USER_WRITE = "user:write"
    USER_DELETE = "user:delete"

    # API key management
    APIKEY_READ = "apikey:read"
    APIKEY_WRITE = "apikey:write"
    APIKEY_DELETE = "apikey:delete"

    # Custom nodes
    NODE_READ = "node:read"
    NODE_WRITE = "node:write"
    NODE_EXECUTE = "node:execute"

    # System administration
    SYSTEM_CONFIG = "system:config"
    SYSTEM_MONITOR = "system:monitor"
    SYSTEM_ADMIN = "system:admin"

    # File operations
    FILE_READ = "file:read"
    FILE_WRITE = "file:write"
    FILE_DELETE = "file:delete"


@dataclass
class Role:
    """User role with permissions"""
    name: str
    description: str
    permissions: Set[Permission] = field(default_factory=set)
    inherits_from: List[str] = field(default_factory=list)
    is_system_role: bool = False


class RBACManager:
    """
    Enterprise RBAC Manager

    Features:
    - Predefined roles (admin, user, viewer, api)
    - Custom roles
    - Role inheritance
    - Permission checking
    - Dynamic role assignment
    """

    def __init__(self):
        """Initialize RBAC Manager with predefined roles"""
        self._roles: Dict[str, Role] = {}
        self._user_roles: Dict[str, Set[str]] = {}  # user_id -> set of role names

        # Initialize predefined roles
        self._create_predefined_roles()

    def _create_predefined_roles(self):
        """Create system predefined roles"""

        # Viewer role - read-only access
        viewer = Role(
            name="viewer",
            description="Read-only access to workflows and models",
            permissions={
                Permission.WORKFLOW_READ,
                Permission.MODEL_READ,
                Permission.NODE_READ,
                Permission.FILE_READ
            },
            is_system_role=True
        )
        self._roles["viewer"] = viewer

        # User role - standard user capabilities
        user = Role(
            name="user",
            description="Standard user with workflow execution capabilities",
            permissions={
                Permission.WORKFLOW_READ,
                Permission.WORKFLOW_WRITE,
                Permission.WORKFLOW_EXECUTE,
                Permission.MODEL_READ,
                Permission.NODE_READ,
                Permission.NODE_EXECUTE,
                Permission.FILE_READ,
                Permission.FILE_WRITE
            },
            inherits_from=["viewer"],
            is_system_role=True
        )
        self._roles["user"] = user

        # API role - for API access
        api = Role(
            name="api",
            description="API access with limited permissions",
            permissions={
                Permission.WORKFLOW_READ,
                Permission.WORKFLOW_EXECUTE,
                Permission.MODEL_READ,
                Permission.NODE_EXECUTE,
                Permission.APIKEY_READ
            },
            is_system_role=True
        )
        self._roles["api"] = api

        # Admin role - full access
        admin = Role(
            name="admin",
            description="Administrator with full system access",
            permissions=set(Permission),  # All permissions
            inherits_from=["user"],
            is_system_role=True
        )
        self._roles["admin"] = admin

        logger.info("Initialized predefined roles: viewer, user, api, admin")

    def create_role(
        self,
        name: str,
        description: str,
        permissions: Set[Permission],
        inherits_from: Optional[List[str]] = None
    ) -> Role:
        """
        Create custom role

        Args:
            name: Role name (must be unique)
            description: Role description
            permissions: Set of permissions
            inherits_from: List of role names to inherit from

        Returns:
            Created Role object

        Raises:
            ValueError: If role already exists
        """
        if name in self._roles:
            raise ValueError(f"Role '{name}' already exists")

        role = Role(
            name=name,
            description=description,
            permissions=permissions,
            inherits_from=inherits_from or [],
            is_system_role=False
        )

        self._roles[name] = role

        logger.info(f"Created custom role '{name}' with {len(permissions)} permissions")

        return role

    def get_role(self, name: str) -> Optional[Role]:
        """Get role by name"""
        return self._roles.get(name)

    def delete_role(self, name: str) -> bool:
        """
        Delete custom role

        Args:
            name: Role name

        Returns:
            True if deleted successfully

        Raises:
            ValueError: If attempting to delete system role
        """
        if name not in self._roles:
            return False

        role = self._roles[name]

        if role.is_system_role:
            raise ValueError(f"Cannot delete system role '{name}'")

        # Remove role from users
        for user_id in self._user_roles:
            self._user_roles[user_id].discard(name)

        del self._roles[name]

        logger.info(f"Deleted custom role '{name}'")

        return True

    def assign_role(self, user_id: str, role_name: str) -> bool:
        """
        Assign role to user

        Args:
            user_id: User identifier
            role_name: Role name

        Returns:
            True if assigned successfully

        Raises:
            ValueError: If role doesn't exist
        """
        if role_name not in self._roles:
            raise ValueError(f"Role '{role_name}' does not exist")

        if user_id not in self._user_roles:
            self._user_roles[user_id] = set()

        self._user_roles[user_id].add(role_name)

        logger.info(f"Assigned role '{role_name}' to user {user_id}")

        return True

    def revoke_role(self, user_id: str, role_name: str) -> bool:
        """
        Revoke role from user

        Args:
            user_id: User identifier
            role_name: Role name

        Returns:
            True if revoked successfully
        """
        if user_id not in self._user_roles:
            return False

        if role_name in self._user_roles[user_id]:
            self._user_roles[user_id].remove(role_name)
            logger.info(f"Revoked role '{role_name}' from user {user_id}")
            return True

        return False

    def get_user_roles(self, user_id: str) -> Set[str]:
        """Get all roles assigned to user"""
        return self._user_roles.get(user_id, set()).copy()

    def get_user_permissions(self, user_id: str) -> Set[Permission]:
        """
        Get all permissions for user (including inherited)

        Args:
            user_id: User identifier

        Returns:
            Set of all permissions
        """
        permissions = set()
        user_roles = self.get_user_roles(user_id)

        for role_name in user_roles:
            permissions.update(self._get_role_permissions_recursive(role_name))

        return permissions

    def _get_role_permissions_recursive(self, role_name: str, visited: Optional[Set[str]] = None) -> Set[Permission]:
        """
        Get all permissions for role including inherited permissions

        Args:
            role_name: Role name
            visited: Set of visited roles (for cycle detection)

        Returns:
            Set of all permissions
        """
        if visited is None:
            visited = set()

        if role_name in visited:
            # Cycle detected
            return set()

        if role_name not in self._roles:
            return set()

        visited.add(role_name)
        role = self._roles[role_name]

        permissions = role.permissions.copy()

        # Add inherited permissions
        for parent_role in role.inherits_from:
            permissions.update(self._get_role_permissions_recursive(parent_role, visited))

        return permissions

    def has_permission(self, user_id: str, permission: Permission) -> bool:
        """
        Check if user has specific permission

        Args:
            user_id: User identifier
            permission: Permission to check

        Returns:
            True if user has permission
        """
        user_permissions = self.get_user_permissions(user_id)
        return permission in user_permissions

    def has_any_permission(self, user_id: str, permissions: List[Permission]) -> bool:
        """
        Check if user has any of the specified permissions

        Args:
            user_id: User identifier
            permissions: List of permissions to check

        Returns:
            True if user has at least one permission
        """
        user_permissions = self.get_user_permissions(user_id)
        return any(perm in user_permissions for perm in permissions)

    def has_all_permissions(self, user_id: str, permissions: List[Permission]) -> bool:
        """
        Check if user has all specified permissions

        Args:
            user_id: User identifier
            permissions: List of permissions to check

        Returns:
            True if user has all permissions
        """
        user_permissions = self.get_user_permissions(user_id)
        return all(perm in user_permissions for perm in permissions)

    def list_roles(self, include_system: bool = True) -> List[Role]:
        """
        List all roles

        Args:
            include_system: Include system predefined roles

        Returns:
            List of Role objects
        """
        roles = list(self._roles.values())

        if not include_system:
            roles = [r for r in roles if not r.is_system_role]

        return roles

    def get_role_users(self, role_name: str) -> List[str]:
        """
        Get all users with specific role

        Args:
            role_name: Role name

        Returns:
            List of user IDs
        """
        return [
            user_id for user_id, roles in self._user_roles.items()
            if role_name in roles
        ]
