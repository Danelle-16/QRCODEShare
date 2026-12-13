"""Settings manager for QuickShare QR.

Handles loading, saving, and managing persistent application settings
using a JSON file in the user's app data directory.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from core.models import AppSettings

logger = logging.getLogger(__name__)

# Default settings file location
DEFAULT_SETTINGS_DIR = Path.home() / ".quickshare"
DEFAULT_SETTINGS_FILE = DEFAULT_SETTINGS_DIR / "settings.json"


class SettingsManager:
    """Manages persistent application settings.
    
    Settings are stored as a JSON file in the user's home directory
    under ~/.quickshare/settings.json.
    """

    def __init__(self, settings_path: Optional[Path] = None) -> None:
        """Initialize the settings manager.
        
        Args:
            settings_path: Custom path for the settings file.
                          Defaults to ~/.quickshare/settings.json.
        """
        self._settings_path = settings_path or DEFAULT_SETTINGS_FILE
        self._settings: AppSettings = AppSettings()
        self._load()

    @property
    def settings(self) -> AppSettings:
        """Return the current application settings."""
        return self._settings

    def _load(self) -> None:
        """Load settings from the JSON file."""
        if not self._settings_path.exists():
            logger.info("No settings file found, using defaults")
            return

        try:
            with open(self._settings_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._settings = AppSettings.from_dict(data)
            logger.info("Settings loaded from %s", self._settings_path)
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning("Failed to load settings: %s. Using defaults.", e)
            self._settings = AppSettings()

    def save(self) -> None:
        """Save current settings to the JSON file."""
        try:
            self._settings_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._settings_path, "w", encoding="utf-8") as f:
                json.dump(self._settings.to_dict(), f, indent=2)
            logger.info("Settings saved to %s", self._settings_path)
        except OSError as e:
            logger.error("Failed to save settings: %s", e)

    def update(self, **kwargs) -> None:
        """Update one or more settings and save.
        
        Args:
            **kwargs: Setting field names and their new values.
                     Invalid field names are silently ignored.
        """
        for key, value in kwargs.items():
            if hasattr(self._settings, key):
                setattr(self._settings, key, value)
            else:
                logger.warning("Unknown setting: %s", key)
        self.save()

    def reset(self) -> None:
        """Reset all settings to defaults and save."""
        self._settings = AppSettings()
        self.save()
        logger.info("Settings reset to defaults")
