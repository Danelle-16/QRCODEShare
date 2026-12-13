"""Home view for QuickShare QR.

The initial screen where users select files or folders to share
via drag-and-drop or file browser dialogs.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog,
)

from ui.widgets import DragDropZone

logger = logging.getLogger(__name__)


class HomeView(QWidget):
    """Home view — file/folder selection screen.
    
    Signals:
        share_requested(str): Emitted when the user wants to share a file.
            The argument is the absolute file/folder path.
    """

    share_requested = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._selected_path: Optional[Path] = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the home view layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(20)

        # Title
        title = QLabel("Share Files")
        title.setObjectName("titleLabel")
        layout.addWidget(title)

        subtitle = QLabel("Select a file or folder to share over your local network")
        subtitle.setObjectName("subtitleLabel")
        layout.addWidget(subtitle)

        layout.addSpacing(8)

        # Drag & Drop Zone
        self._drop_zone = DragDropZone()
        self._drop_zone.file_dropped.connect(self._on_file_selected)
        layout.addWidget(self._drop_zone, 1)

        # Browse Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        browse_file_btn = QPushButton("📄  Browse File")
        browse_file_btn.setObjectName("secondaryButton")
        browse_file_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_file_btn.clicked.connect(self._browse_file)
        btn_row.addWidget(browse_file_btn)

        browse_folder_btn = QPushButton("📂  Browse Folder")
        browse_folder_btn.setObjectName("secondaryButton")
        browse_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_folder_btn.clicked.connect(self._browse_folder)
        btn_row.addWidget(browse_folder_btn)

        layout.addLayout(btn_row)

        # Share Button
        self._share_btn = QPushButton("🚀  Start Sharing")
        self._share_btn.setObjectName("primaryButton")
        self._share_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._share_btn.setEnabled(False)
        self._share_btn.clicked.connect(self._on_share_clicked)
        layout.addWidget(self._share_btn)

    def _browse_file(self) -> None:
        """Open a file browser dialog."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select File to Share",
            str(Path.home()),
        )
        if path:
            self._on_file_selected(path)

    def _browse_folder(self) -> None:
        """Open a folder browser dialog."""
        path = QFileDialog.getExistingDirectory(
            self,
            "Select Folder to Share",
            str(Path.home()),
        )
        if path:
            self._on_file_selected(path)

    def _on_file_selected(self, path: str) -> None:
        """Handle file/folder selection."""
        self._selected_path = Path(path)
        is_folder = self._selected_path.is_dir()

        # Calculate size
        if is_folder:
            total = sum(f.stat().st_size for f in self._selected_path.rglob("*") if f.is_file())
            size_str = self._format_size(total)
            file_count = sum(1 for f in self._selected_path.rglob("*") if f.is_file())
            size_str = f"{size_str} ({file_count} files)"
        else:
            size_str = self._format_size(self._selected_path.stat().st_size)

        self._drop_zone.set_file_info(
            self._selected_path.name,
            size_str,
            is_folder,
        )
        self._share_btn.setEnabled(True)
        logger.info("Selected: %s (%s)", self._selected_path.name, size_str)

    def _on_share_clicked(self) -> None:
        """Handle the share button click."""
        if self._selected_path:
            self.share_requested.emit(str(self._selected_path))

    def reset(self) -> None:
        """Reset the view to its initial state."""
        self._selected_path = None
        self._drop_zone.reset()
        self._share_btn.setEnabled(False)

    @staticmethod
    def _format_size(size: int) -> str:
        """Format bytes into a human-readable string."""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != "B" else f"{size} {unit}"
            size /= 1024
        return f"{size:.1f} PB"
