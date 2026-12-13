"""Settings view for QuickShare QR.

Provides configuration controls for theme, expiry duration,
server port, and password protection.
"""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QComboBox, QCheckBox, QLineEdit, QFrame,
)

from core.models import AppSettings, Theme

logger = logging.getLogger(__name__)


class SettingsView(QWidget):
    """Settings view — configuration panel.
    
    Signals:
        settings_changed(AppSettings): Emitted when settings are modified.
    """

    settings_changed = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the settings view layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(20)

        # Title
        title = QLabel("Settings")
        title.setObjectName("titleLabel")
        layout.addWidget(title)

        subtitle = QLabel("Configure your sharing preferences")
        subtitle.setObjectName("subtitleLabel")
        layout.addWidget(subtitle)

        layout.addSpacing(8)

        # Theme
        theme_card = self._create_section("🎨  Appearance")
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Theme"))
        theme_layout.addStretch()
        self._theme_combo = QComboBox()
        self._theme_combo.addItems(["Dark", "Light"])
        self._theme_combo.setFixedWidth(140)
        self._theme_combo.currentTextChanged.connect(self._on_setting_changed)
        theme_layout.addWidget(self._theme_combo)
        theme_card.layout().addLayout(theme_layout)
        layout.addWidget(theme_card)

        # Server
        server_card = self._create_section("🌐  Server")
        
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("Port"))
        port_layout.addStretch()
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1024, 65535)
        self._port_spin.setValue(8080)
        self._port_spin.setFixedWidth(140)
        self._port_spin.valueChanged.connect(self._on_setting_changed)
        port_layout.addWidget(self._port_spin)
        server_card.layout().addLayout(port_layout)

        expiry_layout = QHBoxLayout()
        expiry_layout.addWidget(QLabel("Link Expiry (minutes)"))
        expiry_layout.addStretch()
        self._expiry_spin = QSpinBox()
        self._expiry_spin.setRange(0, 1440)
        self._expiry_spin.setValue(60)
        self._expiry_spin.setSpecialValueText("Never")
        self._expiry_spin.setFixedWidth(140)
        self._expiry_spin.valueChanged.connect(self._on_setting_changed)
        expiry_layout.addWidget(self._expiry_spin)
        server_card.layout().addLayout(expiry_layout)

        downloads_layout = QHBoxLayout()
        downloads_layout.addWidget(QLabel("Max Downloads"))
        downloads_layout.addStretch()
        self._downloads_spin = QSpinBox()
        self._downloads_spin.setRange(0, 1000)
        self._downloads_spin.setValue(0)
        self._downloads_spin.setSpecialValueText("Unlimited")
        self._downloads_spin.setFixedWidth(140)
        self._downloads_spin.valueChanged.connect(self._on_setting_changed)
        downloads_layout.addWidget(self._downloads_spin)
        server_card.layout().addLayout(downloads_layout)

        layout.addWidget(server_card)

        # Security
        security_card = self._create_section("🔒  Security")

        self._password_check = QCheckBox("Require Password")
        self._password_check.stateChanged.connect(self._on_password_toggled)
        security_card.layout().addWidget(self._password_check)

        self._password_input = QLineEdit()
        self._password_input.setPlaceholderText("Enter default password")
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.setEnabled(False)
        self._password_input.textChanged.connect(self._on_setting_changed)
        security_card.layout().addWidget(self._password_input)

        layout.addWidget(security_card)

        layout.addStretch()

        # Reset Button
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.setObjectName("secondaryButton")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self._reset_defaults)
        layout.addWidget(reset_btn)

    def _create_section(self, title: str) -> QFrame:
        """Create a styled settings section card."""
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(16)

        lbl = QLabel(title)
        lbl.setStyleSheet("font-size: 15px; font-weight: 600; background: transparent; border: none;")
        card_layout.addWidget(lbl)

        return card

    def load_settings(self, settings: AppSettings) -> None:
        """Populate the UI from an AppSettings object.
        
        Args:
            settings: The settings to display.
        """
        self._theme_combo.setCurrentText(settings.theme.value.capitalize())
        self._port_spin.setValue(settings.port)
        self._expiry_spin.setValue(settings.expiry_minutes)
        self._downloads_spin.setValue(settings.max_downloads)
        self._password_check.setChecked(settings.password_enabled)
        self._password_input.setText(settings.default_password)
        self._password_input.setEnabled(settings.password_enabled)

    def get_settings(self) -> AppSettings:
        """Read the current settings from the UI.
        
        Returns:
            An AppSettings object with the current values.
        """
        return AppSettings(
            theme=Theme.DARK if self._theme_combo.currentText() == "Dark" else Theme.LIGHT,
            port=self._port_spin.value(),
            expiry_minutes=self._expiry_spin.value(),
            max_downloads=self._downloads_spin.value(),
            password_enabled=self._password_check.isChecked(),
            default_password=self._password_input.text(),
        )

    def _on_setting_changed(self) -> None:
        """Emit settings_changed when any setting is modified."""
        self.settings_changed.emit(self.get_settings())

    def _on_password_toggled(self, state: int) -> None:
        """Toggle password input enabled/disabled."""
        enabled = state == Qt.CheckState.Checked.value
        self._password_input.setEnabled(enabled)
        self._on_setting_changed()

    def _reset_defaults(self) -> None:
        """Reset all settings to defaults."""
        self.load_settings(AppSettings())
        self._on_setting_changed()
