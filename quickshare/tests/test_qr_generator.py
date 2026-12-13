"""Tests for QRGenerator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from qr.generator import QRGenerator


class TestQRGenerator:
    """Tests for the QRGenerator class."""

    def test_generate_qr_image(self):
        """Test QR code image generation."""
        img = QRGenerator.generate_qr_image("https://example.com")
        assert img is not None
        assert img.size[0] > 0
        assert img.size[1] > 0

    def test_generate_qr_bytes(self):
        """Test QR code bytes generation."""
        data = QRGenerator.generate_qr_bytes("https://example.com")
        assert isinstance(data, bytes)
        assert len(data) > 0
        # PNG magic bytes
        assert data[:4] == b'\x89PNG'

    def test_generate_qr_different_urls(self):
        """Test that different URLs produce different QR codes."""
        data1 = QRGenerator.generate_qr_bytes("https://example.com/1")
        data2 = QRGenerator.generate_qr_bytes("https://example.com/2")
        assert data1 != data2

    def test_generate_qr_custom_colors(self):
        """Test QR code with custom colors."""
        img = QRGenerator.generate_qr_image(
            "https://example.com",
            fill_color="#ff0000",
            back_color="#00ff00",
        )
        assert img is not None

    def test_generate_qr_with_logo_no_logo(self):
        """Test QR code with logo path=None."""
        img = QRGenerator.generate_qr_with_logo("https://example.com")
        assert img is not None

    def test_generate_qr_long_url(self):
        """Test QR code with a very long URL."""
        long_url = "https://example.com/" + "a" * 500
        data = QRGenerator.generate_qr_bytes(long_url)
        assert len(data) > 0
