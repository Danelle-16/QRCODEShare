"""Custom reusable widgets for QuickShare QR.

Provides specialized UI components: drag-and-drop file zone,
QR code display, and animated buttons.
"""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QPixmap, QImage
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QSizePolicy,
    QFrame,
)

logger = logging.getLogger(__name__)


class DragDropZone(QFrame):
    """A drag-and-drop zone for file and folder selection.
    
    Emits `file_dropped` signal with the path when a file or
    folder is dropped onto the zone. Provides visual feedback
    during drag hover.
    
    Signals:
        file_dropped(str): Emitted with the file/folder path.
    """

    file_dropped = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setObjectName("card")
        self.setMinimumHeight(220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._is_hovering = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the internal UI layout."""
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)

        # Drop icon
        self._icon_label = QLabel("📁")
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setStyleSheet("font-size: 48px; background: transparent; border: none;")
        layout.addWidget(self._icon_label)

        # Main text
        self._text_label = QLabel("Drag & Drop Files Here")
        self._text_label.setObjectName("titleLabel")
        self._text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._text_label.setStyleSheet("font-size: 18px; font-weight: 600; background: transparent; border: none;")
        layout.addWidget(self._text_label)

        # Subtitle
        self._sub_label = QLabel("or use the buttons below to browse")
        self._sub_label.setObjectName("subtitleLabel")
        self._sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sub_label.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self._sub_label)

        self._update_style()

    def _update_style(self) -> None:
        """Update the border style based on hover state."""
        if self._is_hovering:
            self.setStyleSheet("""
                QFrame#card {
                    border: 2px dashed #6c63ff;
                    background-color: rgba(108, 99, 255, 0.08);
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame#card {
                    border: 2px dashed rgba(108, 99, 255, 0.3);
                }
            """)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Handle drag enter — accept files and folders."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._is_hovering = True
            self._update_style()
            self._text_label.setText("Drop to Share!")
            self._icon_label.setText("✨")

    def dragLeaveEvent(self, event) -> None:
        """Handle drag leave — reset visual state."""
        self._is_hovering = False
        self._update_style()
        self._text_label.setText("Drag & Drop Files Here")
        self._icon_label.setText("📁")

    def dropEvent(self, event: QDropEvent) -> None:
        """Handle file drop — emit the path signal."""
        self._is_hovering = False
        self._update_style()
        self._text_label.setText("Drag & Drop Files Here")
        self._icon_label.setText("📁")

        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            logger.info("File dropped: %s", file_path)
            self.file_dropped.emit(file_path)
            event.acceptProposedAction()

    def set_file_info(self, name: str, size: str, is_folder: bool = False) -> None:
        """Update the zone to show selected file info."""
        self._icon_label.setText("📂" if is_folder else "📄")
        self._text_label.setText(name)
        self._text_label.setStyleSheet("font-size: 16px; font-weight: 600; background: transparent; border: none;")
        self._sub_label.setText(size)

    def reset(self) -> None:
        """Reset the zone to its default state."""
        self._icon_label.setText("📁")
        self._text_label.setText("Drag & Drop Files Here")
        self._text_label.setStyleSheet("font-size: 18px; font-weight: 600; background: transparent; border: none;")
        self._sub_label.setText("or use the buttons below to browse")


class QRCodeWidget(QLabel):
    """Displays a QR code image with proper scaling.
    
    Accepts QR code image bytes and displays them scaled
    to fit the widget while maintaining aspect ratio.
    """

    def __init__(self, parent: Optional[QWidget] = None, size: int = 280) -> None:
        super().__init__(parent)
        self._display_size = size
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("""
            background-color: white;
            border-radius: 16px;
            padding: 12px;
        """)

    def set_qr_image(self, image_bytes: bytes) -> None:
        """Set the QR code from raw image bytes.
        
        Args:
            image_bytes: PNG image bytes of the QR code.
        """
        qimage = QImage()
        qimage.loadFromData(image_bytes)
        pixmap = QPixmap.fromImage(qimage)
        scaled = pixmap.scaled(
            self._display_size - 24,  # Account for padding
            self._display_size - 24,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(scaled)

    def clear_qr(self) -> None:
        """Clear the displayed QR code."""
        self.clear()
        self.setText("QR Code")


class CopyableLabel(QFrame):
    """A label with a copy-to-clipboard button.
    
    Shows text with a small copy button that copies the
    content to the system clipboard when clicked.
    """

    def __init__(
        self,
        label: str = "",
        text: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self._text = text
        self._setup_ui(label, text)

    def _setup_ui(self, label: str, text: str) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(16, 12, 16, 12)

        if label:
            lbl = QLabel(label)
            lbl.setObjectName("subtitleLabel")
            lbl.setStyleSheet("font-size: 11px; text-transform: uppercase; letter-spacing: 1px; background: transparent; border: none;")
            layout.addWidget(lbl)

        row = QHBoxLayout()
        row.setSpacing(8)

        self._value_label = QLabel(text)
        self._value_label.setStyleSheet("font-size: 13px; font-weight: 500; background: transparent; border: none;")
        self._value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._value_label.setWordWrap(True)
        row.addWidget(self._value_label, 1)

        copy_btn = QPushButton("📋")
        copy_btn.setFixedSize(32, 32)
        copy_btn.setStyleSheet("""
            QPushButton {
                background: rgba(108, 99, 255, 0.1);
                border: none;
                border-radius: 8px;
                font-size: 16px;
            }
            QPushButton:hover {
                background: rgba(108, 99, 255, 0.2);
            }
        """)
        copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_btn.clicked.connect(self._copy_to_clipboard)
        row.addWidget(copy_btn)

        layout.addLayout(row)

    def _copy_to_clipboard(self) -> None:
        """Copy the text to the system clipboard."""
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(self._text)
            logger.info("Copied to clipboard: %s", self._text[:50])

    def set_text(self, text: str) -> None:
        """Update the displayed text."""
        self._text = text
        self._value_label.setText(text)


class StatCard(QFrame):
    """A small card displaying a label and a numeric value."""

    def __init__(
        self,
        label: str = "",
        value: str = "0",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setFixedHeight(80)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(4)
        layout.setContentsMargins(16, 12, 16, 12)

        self._value_label = QLabel(value)
        self._value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._value_label.setStyleSheet("font-size: 24px; font-weight: 700; color: #6c63ff; background: transparent; border: none;")
        layout.addWidget(self._value_label)

        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setObjectName("subtitleLabel")
        lbl.setStyleSheet("font-size: 11px; background: transparent; border: none;")
        layout.addWidget(lbl)

    def set_value(self, value: str) -> None:
        """Update the displayed value."""
        self._value_label.setText(value)
