"""Local network IP detection for QuickShare QR.

Detects the machine's local IPv4 address on the LAN,
handling multiple network interfaces and filtering out
Docker/LXC bridge interfaces.
"""

from __future__ import annotations

import logging
import os
import socket
import subprocess

logger = logging.getLogger(__name__)

# Interface name patterns to skip (Docker, LXC, VPN tunnels, virtual adapters, etc.)
SKIP_INTERFACES = {
    "docker", "br-", "lxc", "veth", "virbr", "tun", "tap",
    "wg", "tailscale", "vbox", "vmnet", "zt", "hamachi", "utun", "sec",
}


class IPDetector:
    """Detects the local IPv4 address for LAN file sharing.
    
    Uses a UDP socket trick to determine which interface
    would be used to reach an external address, without
    actually sending any data. Falls back to parsing `ip addr`
    output on Linux to find the WiFi/Ethernet interface.
    """

    @staticmethod
    def get_local_ipv4() -> str:
        """Detect the local IPv4 address.
        
        Uses multiple strategies:
        1. Parse `ip addr` to find the real WiFi/Ethernet interface
        2. UDP socket trick (connect to 8.8.8.8)
        3. Hostname resolution
        
        Returns:
            The local IPv4 address as a string (e.g., '192.168.1.100').
            Falls back to '127.0.0.1' if detection fails.
        """
        # Strategy 1: Parse `ip addr` for the actual WiFi/Ethernet IP
        # This is the most reliable on Linux with Docker installed
        try:
            ip = IPDetector._get_ip_from_real_interface()
            if ip:
                logger.info("Detected local IP via interface scan: %s", ip)
                return ip
        except Exception as e:
            logger.debug("Interface scan failed: %s", e)

        # Strategy 2: UDP socket trick
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                ip = s.getsockname()[0]
                logger.info("Detected local IP via socket: %s", ip)
                return ip
        except (socket.error, OSError) as e:
            logger.warning("IP detection via socket failed: %s", e)

        # Strategy 3: Hostname resolution
        try:
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            if not ip.startswith("127."):
                logger.info("Detected local IP via hostname: %s", ip)
                return ip
        except socket.error as e:
            logger.warning("IP detection via hostname failed: %s", e)

        logger.warning("Could not detect local IP, falling back to 127.0.0.1")
        return "127.0.0.1"

    @staticmethod
    def _get_ip_from_real_interface() -> str | None:
        """Find the IP of the real WiFi or Ethernet interface.
        
        Parses `ip -4 addr show` output and filters out
        Docker, LXC, bridge, and virtual interfaces.
        
        Returns:
            The IP address string, or None if not found.
        """
        try:
            result = subprocess.run(
                ["ip", "-4", "-o", "addr", "show"],
                capture_output=True, text=True, timeout=5,
            )
            if result.returncode != 0:
                return None

            for line in result.stdout.strip().split("\n"):
                # Format: "3: wlp0s20f3    inet 172.17.145.238/24 ..."
                parts = line.split()
                if len(parts) < 4:
                    continue

                iface = parts[1].rstrip(":")
                
                # Skip loopback
                if iface == "lo":
                    continue

                # Skip Docker, LXC, bridge, and virtual interfaces
                if any(iface.startswith(prefix) for prefix in SKIP_INTERFACES):
                    continue

                # Extract IP (remove CIDR notation)
                for i, part in enumerate(parts):
                    if part == "inet" and i + 1 < len(parts):
                        ip = parts[i + 1].split("/")[0]
                        if not ip.startswith("127."):
                            logger.debug("Found real interface %s with IP %s", iface, ip)
                            return ip

        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass

        return None

    @staticmethod
    def get_all_ipv4_addresses() -> list[str]:
        """Get all local IPv4 addresses across all interfaces.
        
        Returns:
            List of IPv4 address strings, excluding loopback.
        """
        addresses = []
        try:
            hostname = socket.gethostname()
            for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
                ip = info[4][0]
                if not ip.startswith("127.") and ip not in addresses:
                    addresses.append(ip)
        except socket.error as e:
            logger.warning("Failed to enumerate addresses: %s", e)

        if not addresses:
            primary = IPDetector.get_local_ipv4()
            if primary != "127.0.0.1":
                addresses.append(primary)

        return addresses

    @staticmethod
    def is_valid_ipv4(ip: str) -> bool:
        """Check if a string is a valid IPv4 address.
        
        Args:
            ip: The string to validate.
            
        Returns:
            True if the string is a valid IPv4 address.
        """
        try:
            socket.inet_aton(ip)
            return True
        except socket.error:
            return False
