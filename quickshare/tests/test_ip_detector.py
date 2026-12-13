"""Tests for IPDetector."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from network.ip_detector import IPDetector


class TestIPDetector:
    """Tests for the IPDetector class."""

    def test_get_local_ipv4_returns_string(self):
        """Test that get_local_ipv4 returns a string."""
        ip = IPDetector.get_local_ipv4()
        assert isinstance(ip, str)
        assert len(ip) > 0

    def test_get_local_ipv4_valid_format(self):
        """Test that the returned IP is a valid IPv4 address."""
        ip = IPDetector.get_local_ipv4()
        parts = ip.split(".")
        assert len(parts) == 4
        for part in parts:
            assert 0 <= int(part) <= 255

    def test_is_valid_ipv4_valid(self):
        """Test valid IPv4 addresses."""
        assert IPDetector.is_valid_ipv4("192.168.1.1")
        assert IPDetector.is_valid_ipv4("10.0.0.1")
        assert IPDetector.is_valid_ipv4("127.0.0.1")
        assert IPDetector.is_valid_ipv4("0.0.0.0")

    def test_is_valid_ipv4_invalid(self):
        """Test invalid IPv4 addresses."""
        assert not IPDetector.is_valid_ipv4("not.an.ip")
        assert not IPDetector.is_valid_ipv4("256.0.0.1")
        assert not IPDetector.is_valid_ipv4("")
        assert not IPDetector.is_valid_ipv4("abc")

    def test_get_all_ipv4_addresses(self):
        """Test getting all IPv4 addresses."""
        addresses = IPDetector.get_all_ipv4_addresses()
        assert isinstance(addresses, list)
        for addr in addresses:
            assert IPDetector.is_valid_ipv4(addr)
            assert not addr.startswith("127.")
