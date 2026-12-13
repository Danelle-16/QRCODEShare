"""Main window for QuickShare QR.

The primary application window with sidebar navigation
and stacked views for Home, Sharing, and Settings.
"""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QStackedWidget, QLabel, QSizePolicy,
)

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window with sidebar navigation.
    
    Contains three views accessible via sidebar:
    - Home: File/folder selection
    - Sharing: Active share display (QR code + stats)
    - Settings: App configuration
    """

    # View indices
    HOME_VIEW = 0
    SHARING_VIEW = 1
    SETTINGS_VIEW = 2

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("QuickShare QR")
        self.setMinimumSize(900, 650)
        self.resize(960, 700)
        self._nav_buttons: list[QPushButton] = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the main window layout."""
        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        sidebar = self._create_sidebar()
        main_layout.addWidget(sidebar)

        # Content Area
        self._stack = QStackedWidget()
        self._stack.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        main_layout.addWidget(self._stack, 1)

    def _create_sidebar(self) -> QWidget:
        """Create the sidebar navigation panel."""
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 20, 12, 20)
        layout.setSpacing(4)

        # App branding
        brand = QLabel("⚡ QuickShare QR")
        brand.setStyleSheet(
            "font-size: 16px; font-weight: 700; color: #6c63ff; "
            "padding: 8px 12px; margin-bottom: 16px; background: transparent;"
        )
        layout.addWidget(brand)

        # Navigation buttons
        nav_items = [
            ("🏠  Home", self.HOME_VIEW),
            ("📡  Sharing", self.SHARING_VIEW),
            ("⚙️  Settings", self.SETTINGS_VIEW),
        ]

        for label, index in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("navButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, idx=index: self.switch_view(idx))
            self._nav_buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()

        # Version label
        version = QLabel("v1.0.0")
        version.setObjectName("subtitleLabel")
        version.setStyleSheet("font-size: 11px; padding: 8px 12px; background: transparent;")
        layout.addWidget(version)

        # Select Home by default
        if self._nav_buttons:
            self._nav_buttons[0].setChecked(True)

        return sidebar

    def add_view(self, widget: QWidget, index: int) -> None:
        """Add a view widget at the specified index.
        
        Args:
            widget: The view widget to add.
            index: The view index (HOME_VIEW, SHARING_VIEW, SETTINGS_VIEW).
        """
        # Ensure stack has enough pages
        while self._stack.count() <= index:
            self._stack.addWidget(QWidget())
        self._stack.removeWidget(self._stack.widget(index))
        self._stack.insertWidget(index, widget)

    def switch_view(self, index: int) -> None:
        """Switch to the specified view.
        
        Args:
            index: The view index to switch to.
        """
        if 0 <= index < self._stack.count():
            self._stack.setCurrentIndex(index)

            # Update nav button states
            for i, btn in enumerate(self._nav_buttons):
                btn.setChecked(i == index)

            logger.debug("Switched to view %d", index)

    def current_view_index(self) -> int:
        """Return the index of the currently visible view."""
        return self._stack.currentIndex()
