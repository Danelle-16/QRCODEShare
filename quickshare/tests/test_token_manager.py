"""Tests for TokenManager."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from security.token_manager import TokenManager


class TestTokenManager:
    """Tests for the TokenManager class."""

    def test_generate_token_unique(self):
        """Test that generated tokens are unique."""
        tokens = {TokenManager.generate_token() for _ in range(100)}
        assert len(tokens) == 100

    def test_generate_token_format(self):
        """Test that tokens are valid UUID4 format."""
        token = TokenManager.generate_token()
        parts = token.split("-")
        assert len(parts) == 5
        assert len(token) == 36

    def test_generate_short_token(self):
        """Test short token generation."""
        token = TokenManager.generate_short_token(8)
        assert len(token) == 8

    def test_hash_password(self):
        """Test password hashing produces salt:hash format."""
        hashed = TokenManager.hash_password("test123")
        assert ":" in hashed
        salt, hash_val = hashed.split(":", 1)
        assert len(salt) == 64  # 32 bytes hex = 64 chars
        assert len(hash_val) == 64  # SHA-256 hex = 64 chars

    def test_verify_password_correct(self):
        """Test that correct password verifies."""
        hashed = TokenManager.hash_password("mypassword")
        assert TokenManager.verify_password("mypassword", hashed)

    def test_verify_password_wrong(self):
        """Test that wrong password fails verification."""
        hashed = TokenManager.hash_password("mypassword")
        assert not TokenManager.verify_password("wrongpassword", hashed)

    def test_verify_password_invalid_hash(self):
        """Test that invalid hash format returns False."""
        assert not TokenManager.verify_password("test", "invalidhash")
        assert not TokenManager.verify_password("test", "")

    def test_hash_different_each_time(self):
        """Test that hashing same password produces different hashes (different salts)."""
        h1 = TokenManager.hash_password("same")
        h2 = TokenManager.hash_password("same")
        assert h1 != h2
