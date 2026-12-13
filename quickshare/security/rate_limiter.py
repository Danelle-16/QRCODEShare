"""Rate limiter for QuickShare QR.

Simple in-memory rate limiter to prevent abuse of
download endpoints. Tracks requests per IP address
within a sliding time window.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)


class RateLimiter:
    """In-memory per-IP rate limiter.
    
    Uses a sliding window approach to limit the number of
    requests from a single IP address within a time period.
    
    Attributes:
        max_requests: Maximum requests allowed in the window.
        window_seconds: Time window in seconds.
    """

    def __init__(
        self,
        max_requests: int = 30,
        window_seconds: int = 60,
    ) -> None:
        """Initialize the rate limiter.
        
        Args:
            max_requests: Maximum requests per window per IP.
            window_seconds: Window duration in seconds.
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, ip_address: str) -> bool:
        """Check if a request from the given IP is allowed.
        
        Args:
            ip_address: The client's IP address.
            
        Returns:
            True if the request is allowed, False if rate limited.
        """
        now = time.time()
        window_start = now - self.window_seconds

        # Clean old entries for this IP
        self._requests[ip_address] = [
            t for t in self._requests[ip_address] if t > window_start
        ]

        if len(self._requests[ip_address]) >= self.max_requests:
            logger.warning("Rate limited: %s (%d requests in %ds)",
                         ip_address, len(self._requests[ip_address]),
                         self.window_seconds)
            return False

        self._requests[ip_address].append(now)
        return True

    def get_remaining(self, ip_address: str) -> int:
        """Get the number of remaining allowed requests for an IP.
        
        Args:
            ip_address: The client's IP address.
            
        Returns:
            Number of remaining requests in the current window.
        """
        now = time.time()
        window_start = now - self.window_seconds
        recent = [t for t in self._requests.get(ip_address, []) if t > window_start]
        return max(0, self.max_requests - len(recent))

    def reset(self, ip_address: Optional[str] = None) -> None:
        """Reset rate limit counters.
        
        Args:
            ip_address: Specific IP to reset. If None, resets all.
        """
        if ip_address:
            self._requests.pop(ip_address, None)
        else:
            self._requests.clear()

    def cleanup(self) -> int:
        """Remove expired entries from all IPs.
        
        Returns:
            Number of IPs cleaned up.
        """
        now = time.time()
        window_start = now - self.window_seconds
        cleaned = 0
        
        empty_ips = []
        for ip, timestamps in self._requests.items():
            self._requests[ip] = [t for t in timestamps if t > window_start]
            if not self._requests[ip]:
                empty_ips.append(ip)
                cleaned += 1
        
        for ip in empty_ips:
            del self._requests[ip]
        
        return cleaned
