"""Token and password management for QuickShare QR.

Provides secure token generation using UUID4 and password
hashing/verification using hashlib (no external deps).
"""

from __future__ import annotations

import hashlib
import logging
import secrets
import uuid

logger = logging.getLogger(__name__)


class TokenManager:
    """Manages secure download tokens and password hashing.
    
    Uses UUID4 for tokens (122 bits of randomness) and
    SHA-256 with salt for password hashing.
    """

    SALT_LENGTH: int = 32

    @staticmethod
    def generate_token() -> str:
        """Generate a cryptographically secure random token.
        
        Returns:
            A UUID4 string (e.g., '550e8400-e29b-41d4-a716-446655440000').
        """
        token = str(uuid.uuid4())
        logger.debug("Generated token: %s...", token[:8])
        return token

    @staticmethod
    def generate_short_token(length: int = 8) -> str:
        """Generate a shorter URL-safe token.
        
        Args:
            length: Number of characters (default 8).
            
        Returns:
            A URL-safe random string.
        """
        return secrets.token_urlsafe(length)[:length]

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password with a random salt using SHA-256.
        
        Args:
            password: The plaintext password.
            
        Returns:
            A string in the format 'salt:hash' for storage.
        """
        salt = secrets.token_hex(TokenManager.SALT_LENGTH)
        hash_value = hashlib.sha256(
            (salt + password).encode("utf-8")
        ).hexdigest()
        return f"{salt}:{hash_value}"

    @staticmethod
    def verify_password(password: str, stored_hash: str) -> bool:
        """Verify a password against a stored hash.
        
        Args:
            password: The plaintext password to verify.
            stored_hash: The stored 'salt:hash' string.
            
        Returns:
            True if the password matches, False otherwise.
        """
        try:
            salt, expected_hash = stored_hash.split(":", 1)
            actual_hash = hashlib.sha256(
                (salt + password).encode("utf-8")
            ).hexdigest()
            # Use constant-time comparison to prevent timing attacks
            return secrets.compare_digest(actual_hash, expected_hash)
        except (ValueError, AttributeError):
            logger.warning("Invalid stored hash format")
            return False
