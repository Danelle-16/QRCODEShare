"""Sharing view for QuickShare QR.

Displays the QR code, download URL, IP address, download counter,
and remaining time while a file is being shared.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
)

from ui.widgets import QRCodeWidget, CopyableLabel, StatCard

logger = logging.getLogger(__name__)


class SharingView(QWidget):
    """Sharing view — shown while a file is actively being shared.
    
    Displays QR code, download URL, stats, and stop control.
    
    Signals:
        stop_requested: Emitted when the user clicks Stop Sharing.
    """

    stop_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._expires_at: Optional[datetime] = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_timer)
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the sharing view layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        # Title
        title = QLabel("Sharing Active")
        title.setObjectName("titleLabel")
        layout.addWidget(title)

        self._status_label = QLabel("📡 Waiting for connections...")
        self._status_label.setObjectName("subtitleLabel")
        layout.addWidget(self._status_label)

        layout.addSpacing(8)

        # QR Code (centered)
        qr_container = QHBoxLayout()
        qr_container.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_widget = QRCodeWidget(size=260)
        qr_container.addWidget(self._qr_widget)
        layout.addLayout(qr_container)

        layout.addSpacing(8)

        # URL & IP
        self._url_label = CopyableLabel(label="DOWNLOAD URL", text="")
        layout.addWidget(self._url_label)

        self._ip_label = CopyableLabel(label="IP ADDRESS", text="")
        layout.addWidget(self._ip_label)

        # Stats Row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)

        self._download_stat = StatCard(label="Downloads", value="0")
        stats_row.addWidget(self._download_stat)

        self._time_stat = StatCard(label="Time Left", value="∞")
        stats_row.addWidget(self._time_stat)

        layout.addLayout(stats_row)

        layout.addStretch()

        # Stop Button
        self._stop_btn = QPushButton("⏹  Stop Sharing")
        self._stop_btn.setObjectName("dangerButton")
        self._stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._stop_btn.clicked.connect(self._on_stop_clicked)
        layout.addWidget(self._stop_btn)

    def set_sharing_info(
        self,
        qr_bytes: bytes,
        url: str,
        ip: str,
        port: int,
        file_name: str,
        expires_at: Optional[datetime] = None,
    ) -> None:
        """Populate the view with sharing details.
        
        Args:
            qr_bytes: PNG bytes of the QR code.
            url: Full download URL.
            ip: Local IP address.
            port: Server port.
            file_name: Name of the shared file.
            expires_at: Expiry timestamp (None = never).
        """
        self._qr_widget.set_qr_image(qr_bytes)
        self._url_label.set_text(url)
        self._ip_label.set_text(f"{ip}:{port}")
        self._status_label.setText(f"📡 Sharing: {file_name}")
        self._expires_at = expires_at

        if expires_at:
            self._timer.start(1000)  # Update every second
            self._update_timer()
        else:
            self._time_stat.set_value("∞")

    def update_download_count(self, count: int) -> None:
        """Update the download counter display."""
        self._download_stat.set_value(str(count))
        if count > 0:
            self._status_label.setText(f"📡 {count} download(s) completed")

    def _update_timer(self) -> None:
        """Update the countdown timer."""
        if self._expires_at is None:
            return

        now = datetime.now(timezone.utc)
        remaining = self._expires_at - now

        if remaining.total_seconds() <= 0:
            self._time_stat.set_value("Expired")
            self._timer.stop()
            self.stop_requested.emit()
            return

        total_secs = int(remaining.total_seconds())
        hours = total_secs // 3600
        minutes = (total_secs % 3600) // 60
        seconds = total_secs % 60

        if hours > 0:
            self._time_stat.set_value(f"{hours}h {minutes}m")
        elif minutes > 0:
            self._time_stat.set_value(f"{minutes}m {seconds}s")
        else:
            self._time_stat.set_value(f"{seconds}s")

    def _on_stop_clicked(self) -> None:
        """Handle the stop button click."""
        self._timer.stop()
        self.stop_requested.emit()

    def reset(self) -> None:
        """Reset the view to its initial state."""
        self._timer.stop()
        self._qr_widget.clear_qr()
        self._url_label.set_text("")
        self._ip_label.set_text("")
        self._download_stat.set_value("0")
        self._time_stat.set_value("∞")
        self._status_label.setText("📡 Waiting for connections...")
        self._expires_at = None
