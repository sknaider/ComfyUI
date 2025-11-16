"""
API Key Manager
Handles API key generation, validation, rotation, and revocation
"""
import secrets
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class APIKey:
    """API Key metadata"""
    key_id: str
    user_id: str
    name: str
    key_hash: str
    created_at: datetime
    expires_at: Optional[datetime] = None
    last_used_at: Optional[datetime] = None
    is_active: bool = True
    permissions: List[str] = field(default_factory=list)
    rate_limit: Optional[int] = None  # requests per minute
    metadata: Dict = field(default_factory=dict)


class APIKeyManager:
    """
    Enterprise API Key Manager

    Features:
    - Secure key generation with prefix
    - Key rotation
    - Expiration and revocation
    - Usage tracking
    - Per-key permissions and rate limits
    """

    def __init__(self, key_prefix: str = "comfy"):
        """
        Initialize API Key Manager

        Args:
            key_prefix: Prefix for generated API keys
        """
        self.key_prefix = key_prefix

        # In-memory storage (replace with database in production)
        self._keys: Dict[str, APIKey] = {}

    def generate_api_key(
        self,
        user_id: str,
        name: str,
        expires_days: Optional[int] = None,
        permissions: Optional[List[str]] = None,
        rate_limit: Optional[int] = None,
        metadata: Optional[Dict] = None
    ) -> tuple[str, APIKey]:
        """
        Generate new API key

        Args:
            user_id: User identifier
            name: Descriptive name for the key
            expires_days: Days until expiration (None for no expiration)
            permissions: List of permissions for this key
            rate_limit: Rate limit in requests per minute
            metadata: Additional metadata

        Returns:
            Tuple of (plain_text_key, APIKey object)
        """
        # Generate secure random key
        random_part = secrets.token_urlsafe(32)
        plain_key = f"{self.key_prefix}_{random_part}"

        # Hash the key for storage
        key_hash = self._hash_key(plain_key)

        # Generate key ID
        key_id = secrets.token_urlsafe(16)

        # Calculate expiration
        expires_at = None
        if expires_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_days)

        # Create API key object
        api_key = APIKey(
            key_id=key_id,
            user_id=user_id,
            name=name,
            key_hash=key_hash,
            created_at=datetime.utcnow(),
            expires_at=expires_at,
            permissions=permissions or [],
            rate_limit=rate_limit,
            metadata=metadata or {}
        )

        # Store key
        self._keys[key_id] = api_key

        logger.info(
            f"Generated API key '{name}' (ID: {key_id}) for user {user_id}, "
            f"expires: {expires_at or 'never'}"
        )

        return plain_key, api_key

    def validate_api_key(self, plain_key: str) -> Optional[APIKey]:
        """
        Validate API key and return metadata

        Args:
            plain_key: Plain text API key

        Returns:
            APIKey object if valid, None otherwise
        """
        # Verify key format
        if not plain_key.startswith(f"{self.key_prefix}_"):
            logger.warning("Invalid API key format")
            return None

        key_hash = self._hash_key(plain_key)

        # Find matching key
        for key_id, api_key in self._keys.items():
            if api_key.key_hash == key_hash:
                # Check if key is active
                if not api_key.is_active:
                    logger.warning(f"API key {key_id} is inactive")
                    return None

                # Check expiration
                if api_key.expires_at and datetime.utcnow() > api_key.expires_at:
                    logger.warning(f"API key {key_id} has expired")
                    return None

                # Update last used timestamp
                api_key.last_used_at = datetime.utcnow()

                logger.debug(f"API key {key_id} validated successfully")
                return api_key

        logger.warning("API key not found or invalid")
        return None

    def revoke_api_key(self, key_id: str) -> bool:
        """
        Revoke an API key

        Args:
            key_id: API key identifier

        Returns:
            True if revoked successfully
        """
        if key_id in self._keys:
            self._keys[key_id].is_active = False
            logger.info(f"Revoked API key {key_id}")
            return True

        logger.warning(f"API key {key_id} not found")
        return False

    def rotate_api_key(
        self,
        key_id: str,
        grace_period_hours: int = 24
    ) -> Optional[tuple[str, APIKey]]:
        """
        Rotate an API key (generate new one, keep old one active for grace period)

        Args:
            key_id: API key identifier to rotate
            grace_period_hours: Hours to keep old key active

        Returns:
            Tuple of (new_plain_key, new_APIKey) or None if key not found
        """
        if key_id not in self._keys:
            logger.warning(f"Cannot rotate: API key {key_id} not found")
            return None

        old_key = self._keys[key_id]

        # Generate new key with same properties
        new_plain_key, new_key = self.generate_api_key(
            user_id=old_key.user_id,
            name=f"{old_key.name} (rotated)",
            expires_days=(old_key.expires_at - datetime.utcnow()).days if old_key.expires_at else None,
            permissions=old_key.permissions,
            rate_limit=old_key.rate_limit,
            metadata={**old_key.metadata, "rotated_from": key_id}
        )

        # Schedule old key for deactivation after grace period
        old_key.expires_at = datetime.utcnow() + timedelta(hours=grace_period_hours)
        old_key.metadata["rotation_scheduled"] = True
        old_key.metadata["replaced_by"] = new_key.key_id

        logger.info(
            f"Rotated API key {key_id} to {new_key.key_id}, "
            f"old key expires in {grace_period_hours} hours"
        )

        return new_plain_key, new_key

    def list_user_keys(self, user_id: str, include_inactive: bool = False) -> List[APIKey]:
        """
        List all API keys for a user

        Args:
            user_id: User identifier
            include_inactive: Include inactive/expired keys

        Returns:
            List of APIKey objects
        """
        keys = [
            key for key in self._keys.values()
            if key.user_id == user_id
        ]

        if not include_inactive:
            now = datetime.utcnow()
            keys = [
                key for key in keys
                if key.is_active and (not key.expires_at or key.expires_at > now)
            ]

        return keys

    def get_key_usage_stats(self, key_id: str) -> Optional[Dict]:
        """
        Get usage statistics for an API key

        Args:
            key_id: API key identifier

        Returns:
            Dictionary with usage stats or None if key not found
        """
        if key_id not in self._keys:
            return None

        key = self._keys[key_id]

        stats = {
            "key_id": key.key_id,
            "name": key.name,
            "created_at": key.created_at.isoformat(),
            "last_used_at": key.last_used_at.isoformat() if key.last_used_at else None,
            "is_active": key.is_active,
            "expires_at": key.expires_at.isoformat() if key.expires_at else None,
            "permissions": key.permissions,
            "rate_limit": key.rate_limit
        }

        # Calculate days since last use
        if key.last_used_at:
            days_since_use = (datetime.utcnow() - key.last_used_at).days
            stats["days_since_last_use"] = days_since_use
        else:
            stats["days_since_last_use"] = None

        return stats

    def cleanup_expired_keys(self) -> int:
        """
        Remove expired API keys from storage

        Returns:
            Number of keys removed
        """
        now = datetime.utcnow()
        expired_keys = [
            key_id for key_id, key in self._keys.items()
            if key.expires_at and key.expires_at < now
        ]

        for key_id in expired_keys:
            del self._keys[key_id]

        if expired_keys:
            logger.info(f"Cleaned up {len(expired_keys)} expired API keys")

        return len(expired_keys)

    def _hash_key(self, plain_key: str) -> str:
        """
        Hash API key using SHA-256

        Args:
            plain_key: Plain text API key

        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(plain_key.encode()).hexdigest()
