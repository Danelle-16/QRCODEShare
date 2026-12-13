"""QR code generator for QuickShare QR.

Generates QR codes from URLs as both PIL Images and raw PNG bytes,
suitable for display in the PySide6 UI and browser pages.
"""

from __future__ import annotations

import io
import logging
from typing import Optional

import qrcode
from PIL import Image
from qrcode.constants import ERROR_CORRECT_H
from qrcode.image.pil import PilImage

logger = logging.getLogger(__name__)


class QRGenerator:
    """Generates QR codes for download URLs.
    
    Creates high-quality QR codes with error correction level H
    (can recover ~30% damage), suitable for scanning from phone screens.
    """

    # QR code styling constants
    DEFAULT_BOX_SIZE: int = 10
    DEFAULT_BORDER: int = 2
    FILL_COLOR: str = "#1a1a2e"
    BACK_COLOR: str = "#ffffff"

    @staticmethod
    def generate_qr_image(
        url: str,
        box_size: int = DEFAULT_BOX_SIZE,
        border: int = DEFAULT_BORDER,
        fill_color: str = FILL_COLOR,
        back_color: str = BACK_COLOR,
    ) -> Image.Image:
        """Generate a QR code as a PIL Image.
        
        Args:
            url: The URL to encode in the QR code.
            box_size: Size of each QR code box in pixels.
            border: Border width in boxes.
            fill_color: Color of the QR code modules.
            back_color: Background color.
            
        Returns:
            A PIL Image containing the QR code.
        """
        qr = qrcode.QRCode(
            version=None,  # Auto-size
            error_correction=ERROR_CORRECT_H,
            box_size=box_size,
            border=border,
        )
        qr.add_data(url)
        qr.make(fit=True)

        img = qr.make_image(
            image_factory=PilImage,
            fill_color=fill_color,
            back_color=back_color,
        )
        logger.info("Generated QR code for: %s", url[:50] + "..." if len(url) > 50 else url)
        return img.get_image()

    @staticmethod
    def generate_qr_bytes(
        url: str,
        box_size: int = DEFAULT_BOX_SIZE,
        border: int = DEFAULT_BORDER,
        fill_color: str = FILL_COLOR,
        back_color: str = BACK_COLOR,
        format: str = "PNG",
    ) -> bytes:
        """Generate a QR code as PNG bytes.
        
        Args:
            url: The URL to encode in the QR code.
            box_size: Size of each QR code box in pixels.
            border: Border width in boxes.
            fill_color: Color of the QR code modules.
            back_color: Background color.
            format: Image format (PNG, JPEG, etc.).
            
        Returns:
            Raw image bytes of the QR code.
        """
        img = QRGenerator.generate_qr_image(
            url=url,
            box_size=box_size,
            border=border,
            fill_color=fill_color,
            back_color=back_color,
        )
        buffer = io.BytesIO()
        img.save(buffer, format=format)
        return buffer.getvalue()

    @staticmethod
    def generate_qr_with_logo(
        url: str,
        logo_path: Optional[str] = None,
        box_size: int = DEFAULT_BOX_SIZE,
        border: int = DEFAULT_BORDER,
    ) -> Image.Image:
        """Generate a QR code with an optional center logo.
        
        Uses high error correction to maintain readability
        even with a logo covering the center ~10% of the code.
        
        Args:
            url: The URL to encode.
            logo_path: Path to a logo image file. If None, no logo is added.
            box_size: Size of each QR code box in pixels.
            border: Border width in boxes.
            
        Returns:
            A PIL Image with the QR code (and optional logo).
        """
        qr_img = QRGenerator.generate_qr_image(
            url=url, box_size=box_size, border=border
        )

        if logo_path is None:
            return qr_img

        try:
            logo = Image.open(logo_path).convert("RGBA")
            # Scale logo to ~10% of QR code area
            qr_width, qr_height = qr_img.size
            logo_max_size = int(min(qr_width, qr_height) * 0.25)
            logo.thumbnail((logo_max_size, logo_max_size), Image.Resampling.LANCZOS)

            # Center the logo
            logo_pos = (
                (qr_width - logo.size[0]) // 2,
                (qr_height - logo.size[1]) // 2,
            )
            qr_img = qr_img.convert("RGBA")
            qr_img.paste(logo, logo_pos, logo)
            return qr_img.convert("RGB")
        except (FileNotFoundError, OSError) as e:
            logger.warning("Failed to add logo: %s", e)
            return qr_img
