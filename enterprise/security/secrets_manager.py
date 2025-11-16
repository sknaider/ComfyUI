"""
Secrets Manager
Secure storage and retrieval of secrets with encryption
Supports environment variables, file-based secrets, and external providers
"""
import os
import json
import base64
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2

logger = logging.getLogger(__name__)


class SecretsManager:
    """
    Enterprise Secrets Manager

    Features:
    - Environment variable loading
    - Encrypted file storage
    - Secret rotation
    - Integration points for HashiCorp Vault, AWS Secrets Manager
    - In-memory caching with TTL
    """

    def __init__(
        self,
        encryption_key: Optional[str] = None,
        secrets_file: Optional[str] = None,
        use_env: bool = True
    ):
        """
        Initialize Secrets Manager

        Args:
            encryption_key: Master encryption key (defaults to env var COMFY_MASTER_KEY)
            secrets_file: Path to encrypted secrets file
            use_env: Load secrets from environment variables
        """
        self.use_env = use_env
        self.secrets_file = secrets_file

        # Initialize encryption
        self._cipher = None
        if encryption_key or os.getenv("COMFY_MASTER_KEY"):
            key = encryption_key or os.getenv("COMFY_MASTER_KEY")
            self._cipher = self._create_cipher(key)

        # In-memory secret storage
        self._secrets: Dict[str, Any] = {}

        # Load secrets
        self._load_secrets()

    def _create_cipher(self, password: str) -> Fernet:
        """
        Create Fernet cipher from password

        Args:
            password: Master password

        Returns:
            Fernet cipher instance
        """
        # Derive key from password using PBKDF2
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'comfyui-enterprise-salt',  # In production, use random salt stored separately
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return Fernet(key)

    def _load_secrets(self):
        """Load secrets from all configured sources"""

        # Load from environment variables
        if self.use_env:
            self._load_from_env()

        # Load from encrypted file
        if self.secrets_file and os.path.exists(self.secrets_file):
            self._load_from_file()

        logger.info(f"Loaded {len(self._secrets)} secrets from configured sources")

    def _load_from_env(self):
        """Load secrets from environment variables with COMFY_ prefix"""
        env_secrets = {
            key.replace("COMFY_", "", 1).lower(): value
            for key, value in os.environ.items()
            if key.startswith("COMFY_")
        }

        self._secrets.update(env_secrets)

        logger.debug(f"Loaded {len(env_secrets)} secrets from environment variables")

    def _load_from_file(self):
        """Load and decrypt secrets from file"""
        if not self._cipher:
            logger.warning("Cannot load encrypted secrets file: no encryption key provided")
            return

        try:
            with open(self.secrets_file, 'rb') as f:
                encrypted_data = f.read()

            decrypted_data = self._cipher.decrypt(encrypted_data)
            file_secrets = json.loads(decrypted_data.decode())

            self._secrets.update(file_secrets)

            logger.info(f"Loaded {len(file_secrets)} secrets from file {self.secrets_file}")

        except Exception as e:
            logger.error(f"Failed to load secrets from file: {str(e)}")

    def get_secret(self, key: str, default: Optional[Any] = None) -> Optional[Any]:
        """
        Get secret value

        Args:
            key: Secret key (case-insensitive)
            default: Default value if secret not found

        Returns:
            Secret value or default
        """
        normalized_key = key.lower()

        value = self._secrets.get(normalized_key, default)

        if value is None:
            logger.warning(f"Secret '{key}' not found")

        return value

    def set_secret(self, key: str, value: Any, persist: bool = False):
        """
        Set secret value

        Args:
            key: Secret key
            value: Secret value
            persist: Save to encrypted file
        """
        normalized_key = key.lower()
        self._secrets[normalized_key] = value

        logger.debug(f"Set secret '{key}'")

        if persist and self.secrets_file:
            self._save_to_file()

    def delete_secret(self, key: str, persist: bool = False) -> bool:
        """
        Delete secret

        Args:
            key: Secret key
            persist: Remove from encrypted file

        Returns:
            True if deleted
        """
        normalized_key = key.lower()

        if normalized_key in self._secrets:
            del self._secrets[normalized_key]
            logger.info(f"Deleted secret '{key}'")

            if persist and self.secrets_file:
                self._save_to_file()

            return True

        return False

    def _save_to_file(self):
        """Encrypt and save secrets to file"""
        if not self._cipher:
            logger.error("Cannot save secrets: no encryption key provided")
            return

        try:
            # Create directory if needed
            Path(self.secrets_file).parent.mkdir(parents=True, exist_ok=True)

            # Encrypt secrets
            json_data = json.dumps(self._secrets, indent=2).encode()
            encrypted_data = self._cipher.encrypt(json_data)

            # Write to file with secure permissions
            with open(self.secrets_file, 'wb') as f:
                f.write(encrypted_data)

            # Set file permissions (owner read/write only)
            os.chmod(self.secrets_file, 0o600)

            logger.info(f"Saved {len(self._secrets)} secrets to {self.secrets_file}")

        except Exception as e:
            logger.error(f"Failed to save secrets to file: {str(e)}")

    def rotate_secret(self, key: str, new_value: Any, persist: bool = True):
        """
        Rotate secret value (useful for API keys, passwords)

        Args:
            key: Secret key
            new_value: New secret value
            persist: Save to file
        """
        old_value = self.get_secret(key)

        self.set_secret(key, new_value, persist=persist)

        logger.info(f"Rotated secret '{key}'")

        # Optionally store old value temporarily for rollback
        if old_value:
            self.set_secret(f"{key}_previous", old_value, persist=persist)

    def list_secret_keys(self) -> list:
        """
        List all secret keys (not values)

        Returns:
            List of secret keys
        """
        return list(self._secrets.keys())

    def clear_cache(self):
        """Clear in-memory secret cache"""
        self._secrets.clear()
        logger.info("Cleared secret cache")

    def reload(self):
        """Reload secrets from all sources"""
        self.clear_cache()
        self._load_secrets()
        logger.info("Reloaded all secrets")

    # Integration methods for external secret providers

    def load_from_vault(self, vault_url: str, vault_token: str, secret_path: str):
        """
        Load secrets from HashiCorp Vault

        Args:
            vault_url: Vault server URL
            vault_token: Vault access token
            secret_path: Path to secrets in Vault

        Note: Requires hvac library (pip install hvac)
        """
        try:
            import hvac

            client = hvac.Client(url=vault_url, token=vault_token)

            if not client.is_authenticated():
                logger.error("Vault authentication failed")
                return

            # Read secrets from Vault
            response = client.secrets.kv.v2.read_secret_version(path=secret_path)
            vault_secrets = response['data']['data']

            self._secrets.update(vault_secrets)

            logger.info(f"Loaded {len(vault_secrets)} secrets from Vault")

        except ImportError:
            logger.error("hvac library not installed. Install with: pip install hvac")
        except Exception as e:
            logger.error(f"Failed to load from Vault: {str(e)}")

    def load_from_aws_secrets_manager(self, secret_name: str, region_name: str = "us-east-1"):
        """
        Load secrets from AWS Secrets Manager

        Args:
            secret_name: Name of secret in AWS Secrets Manager
            region_name: AWS region

        Note: Requires boto3 library (pip install boto3)
        """
        try:
            import boto3
            from botocore.exceptions import ClientError

            session = boto3.session.Session()
            client = session.client(
                service_name='secretsmanager',
                region_name=region_name
            )

            try:
                response = client.get_secret_value(SecretId=secret_name)

                if 'SecretString' in response:
                    secret_data = json.loads(response['SecretString'])
                    self._secrets.update(secret_data)
                    logger.info(f"Loaded secrets from AWS Secrets Manager: {secret_name}")
                else:
                    logger.error("Secret is not a string secret")

            except ClientError as e:
                logger.error(f"AWS Secrets Manager error: {str(e)}")

        except ImportError:
            logger.error("boto3 library not installed. Install with: pip install boto3")
        except Exception as e:
            logger.error(f"Failed to load from AWS Secrets Manager: {str(e)}")


# Convenience functions for global secrets manager instance
_global_secrets_manager: Optional[SecretsManager] = None


def init_secrets_manager(
    encryption_key: Optional[str] = None,
    secrets_file: Optional[str] = None,
    use_env: bool = True
) -> SecretsManager:
    """Initialize global secrets manager"""
    global _global_secrets_manager
    _global_secrets_manager = SecretsManager(
        encryption_key=encryption_key,
        secrets_file=secrets_file,
        use_env=use_env
    )
    return _global_secrets_manager


def get_secret(key: str, default: Optional[Any] = None) -> Optional[Any]:
    """Get secret from global secrets manager"""
    if _global_secrets_manager is None:
        init_secrets_manager()
    return _global_secrets_manager.get_secret(key, default)


def set_secret(key: str, value: Any, persist: bool = False):
    """Set secret in global secrets manager"""
    if _global_secrets_manager is None:
        init_secrets_manager()
    _global_secrets_manager.set_secret(key, value, persist)
