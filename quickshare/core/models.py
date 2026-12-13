"""Data models for QuickShare QR.

Defines the core data structures used throughout the application
for share sessions, download records, and application settings.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional


class ShareType(Enum):
    """Type of content being shared."""
    FILE = "file"
    FOLDER = "folder"


class Theme(Enum):
    """Application theme options."""
    DARK = "dark"
    LIGHT = "light"


@dataclass
class ShareSession:
    """Represents an active file sharing session.
    
    Attributes:
        file_path: Absolute path to the file or folder being shared.
        token: Unique download token (UUID4).
        share_type: Whether sharing a file or folder.
        file_name: Display name of the shared file/folder.
        file_size: Size in bytes (0 for folders until zipped).
        created_at: UTC timestamp when the share was created.
        expires_at: UTC timestamp when the share expires (None = never).
        download_count: Number of completed downloads.
        max_downloads: Maximum allowed downloads (0 = unlimited).
        password_hash: Hashed password if password-protected (None = no password).
        is_active: Whether the share is currently active.
        url: The full download URL.
    """
    file_path: Path
    token: str = field(default_factory=lambda: str(uuid.uuid4()))
    share_type: ShareType = ShareType.FILE
    file_name: str = ""
    file_size: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    download_count: int = 0
    max_downloads: int = 0
    password_hash: Optional[str] = None
    is_active: bool = True
    url: str = ""

    def __post_init__(self) -> None:
        """Set derived fields after initialization."""
        if isinstance(self.file_path, str):
            self.file_path = Path(self.file_path)
        if not self.file_name:
            self.file_name = self.file_path.name
        if self.file_path.is_file() and self.file_size == 0:
            try:
                self.file_size = self.file_path.stat().st_size
            except OSError:
                self.file_size = 0
        if self.file_path.is_dir():
            self.share_type = ShareType.FOLDER

    @property
    def is_expired(self) -> bool:
        """Check if this share has expired."""
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) >= self.expires_at

    @property
    def is_download_limit_reached(self) -> bool:
        """Check if the download limit has been reached."""
        if self.max_downloads == 0:
            return False
        return self.download_count >= self.max_downloads

    @property
    def is_available(self) -> bool:
        """Check if this share is still available for download."""
        return self.is_active and not self.is_expired and not self.is_download_limit_reached

    def format_file_size(self) -> str:
        """Return human-readable file size string."""
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != "B" else f"{size} {unit}"
            size /= 1024
        return f"{size:.1f} PB"


@dataclass
class DownloadRecord:
    """Represents a single download event.
    
    Attributes:
        timestamp: UTC timestamp of the download.
        ip_address: IP address of the downloader.
        user_agent: Browser user agent string.
        file_name: Name of the downloaded file.
        bytes_transferred: Number of bytes successfully transferred.
        token: The share token used.
        completed: Whether the download completed successfully.
    """
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ip_address: str = ""
    user_agent: str = ""
    file_name: str = ""
    bytes_transferred: int = 0
    token: str = ""
    completed: bool = True


@dataclass
class AppSettings:
    """Application settings with sensible defaults.
    
    Attributes:
        theme: UI theme (dark or light).
        port: HTTP server port.
        expiry_minutes: Default link expiry in minutes (0 = never).
        max_downloads: Default max downloads per share (0 = unlimited).
        password_enabled: Whether to require a password by default.
        default_password: Default password (empty = prompt each time).
        auto_stop_after_download: Stop server after last download completes.
    """
    theme: Theme = Theme.DARK
    port: int = 8080
    expiry_minutes: int = 60
    max_downloads: int = 0
    password_enabled: bool = False
    default_password: str = ""
    auto_stop_after_download: bool = False

    def to_dict(self) -> dict:
        """Serialize settings to a dictionary for JSON storage."""
        return {
            "theme": self.theme.value,
            "port": self.port,
            "expiry_minutes": self.expiry_minutes,
            "max_downloads": self.max_downloads,
            "password_enabled": self.password_enabled,
            "default_password": self.default_password,
            "auto_stop_after_download": self.auto_stop_after_download,
        }

    @classmethod
    def from_dict(cls, data: dict) -> AppSettings:
        """Deserialize settings from a dictionary."""
        return cls(
            theme=Theme(data.get("theme", "dark")),
            port=data.get("port", 8080),
            expiry_minutes=data.get("expiry_minutes", 60),
            max_downloads=data.get("max_downloads", 0),
            password_enabled=data.get("password_enabled", False),
            default_password=data.get("default_password", ""),
            auto_stop_after_download=data.get("auto_stop_after_download", False),
        )
