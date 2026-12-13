"""Tests for RateLimiter."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from security.rate_limiter import RateLimiter


class TestRateLimiter:
    """Tests for the RateLimiter class."""

    def test_allows_under_limit(self):
        """Test that requests under the limit are allowed."""
        limiter = RateLimiter(max_requests=5, window_seconds=60)
        for _ in range(5):
            assert limiter.is_allowed("192.168.1.1")

    def test_blocks_over_limit(self):
        """Test that requests over the limit are blocked."""
        limiter = RateLimiter(max_requests=3, window_seconds=60)
        for _ in range(3):
            assert limiter.is_allowed("192.168.1.1")
        assert not limiter.is_allowed("192.168.1.1")

    def test_different_ips_independent(self):
        """Test that rate limits are per-IP."""
        limiter = RateLimiter(max_requests=2, window_seconds=60)
        assert limiter.is_allowed("192.168.1.1")
        assert limiter.is_allowed("192.168.1.1")
        assert not limiter.is_allowed("192.168.1.1")
        # Different IP should still be allowed
        assert limiter.is_allowed("192.168.1.2")

    def test_get_remaining(self):
        """Test remaining request count."""
        limiter = RateLimiter(max_requests=5, window_seconds=60)
        assert limiter.get_remaining("192.168.1.1") == 5
        limiter.is_allowed("192.168.1.1")
        assert limiter.get_remaining("192.168.1.1") == 4

    def test_reset_specific_ip(self):
        """Test resetting a specific IP."""
        limiter = RateLimiter(max_requests=2, window_seconds=60)
        limiter.is_allowed("192.168.1.1")
        limiter.is_allowed("192.168.1.1")
        assert not limiter.is_allowed("192.168.1.1")
        limiter.reset("192.168.1.1")
        assert limiter.is_allowed("192.168.1.1")

    def test_reset_all(self):
        """Test resetting all IPs."""
        limiter = RateLimiter(max_requests=1, window_seconds=60)
        limiter.is_allowed("1.1.1.1")
        limiter.is_allowed("2.2.2.2")
        limiter.reset()
        assert limiter.is_allowed("1.1.1.1")
        assert limiter.is_allowed("2.2.2.2")

    def test_cleanup(self):
        """Test cleaning up expired entries."""
        limiter = RateLimiter(max_requests=10, window_seconds=1)
        limiter.is_allowed("192.168.1.1")
        time.sleep(1.1)
        cleaned = limiter.cleanup()
        assert cleaned >= 1
