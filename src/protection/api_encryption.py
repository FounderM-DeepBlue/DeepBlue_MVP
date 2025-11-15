"""
API key encryption and protection utilities.
"""
from __future__ import annotations

import base64
import secrets
from typing import Any, Dict, Optional, cast

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class APIKeyProtector:
    """Protects API keys and sensitive configuration."""

    def __init__(self, master_password: Optional[str] = None):
        self.master_password = master_password or self._generate_master_password()
        self.fernet = self._create_fernet()

    def _generate_master_password(self) -> str:
        """Generate a secure master password."""
        return secrets.token_urlsafe(32)

    def _create_fernet(self) -> Fernet:
        """Create Fernet encryption instance."""
        # Derive key from master password
        salt = b"stock_analyzer_salt_2024"  # Use a fixed salt for consistency
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.master_password.encode()))
        return Fernet(key)

    def encrypt_api_key(self, api_key: str) -> str:
        """Encrypt an API key."""
        return self.fernet.encrypt(api_key.encode()).decode()

    def decrypt_api_key(self, encrypted_key: str) -> str:
        """Decrypt an API key."""
        try:
            return self.fernet.decrypt(encrypted_key.encode()).decode()
        except Exception:
            return ""

    def encrypt_config(self, config: Dict[str, Any]) -> str:
        """Encrypt configuration dictionary."""
        import json

        config_json = json.dumps(config)
        return self.fernet.encrypt(config_json.encode()).decode()

    def decrypt_config(self, encrypted_config: str) -> Dict[str, Any]:
        """Decrypt configuration dictionary."""
        try:
            import json

            decrypted = self.fernet.decrypt(encrypted_config.encode()).decode()
            payload = json.loads(decrypted)
            if isinstance(payload, dict):
                return cast(Dict[str, Any], payload)
        except Exception:
            pass

        return {}
