"""Share manager for QuickShare QR.

Handles the lifecycle of file sharing sessions: creation, retrieval,
download tracking, expiry enforcement, and history management.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from core.models import DownloadRecord, ShareSession, ShareType
from security.token_manager import TokenManager

logger = logging.getLogger(__name__)


class ShareManager:
    """Manages the lifecycle of file sharing sessions.
    
    Responsible for creating share sessions, tracking downloads,
    enforcing expiry, and maintaining transfer history.
    """

    def __init__(self, token_manager: Optional[TokenManager] = None) -> None:
        """Initialize the share manager.
        
        Args:
            token_manager: Token manager for generating secure tokens.
                          Creates a default one if not provided.
        """
        self._token_manager = token_manager or TokenManager()
        self._active_shares: dict[str, ShareSession] = {}
        self._history: list[DownloadRecord] = []
        self._temp_dir: Optional[Path] = None

    @property
    def active_shares(self) -> dict[str, ShareSession]:
        """Return all currently active share sessions."""
        return dict(self._active_shares)

    def create_share(
        self,
        file_path: str | Path,
        host: str = "0.0.0.0",
        port: int = 8080,
        expiry_minutes: int = 60,
        max_downloads: int = 0,
        password: Optional[str] = None,
    ) -> ShareSession:
        """Create a new file sharing session.
        
        Args:
            file_path: Path to the file or folder to share.
            host: Server host IP for URL generation.
            port: Server port for URL generation.
            expiry_minutes: Minutes until the link expires (0 = never).
            max_downloads: Maximum downloads allowed (0 = unlimited).
            password: Optional password to protect the download.
            
        Returns:
            A new ShareSession with generated token and URL.
            
        Raises:
            FileNotFoundError: If the file_path does not exist.
            ValueError: If the file_path is empty.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Path does not exist: {file_path}")

        token = self._token_manager.generate_token()
        password_hash = None
        if password:
            password_hash = self._token_manager.hash_password(password)

        expires_at = None
        if expiry_minutes > 0:
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)

        # For folders, we'll create a zip on-the-fly during download
        actual_path = file_path
        share_type = ShareType.FOLDER if file_path.is_dir() else ShareType.FILE
        file_size = 0
        if file_path.is_file():
            file_size = file_path.stat().st_size

        session = ShareSession(
            file_path=actual_path,
            token=token,
            share_type=share_type,
            file_name=file_path.name,
            file_size=file_size,
            expires_at=expires_at,
            max_downloads=max_downloads,
            password_hash=password_hash,
            url=f"http://{host}:{port}/download/{token}",
        )

        self._active_shares[token] = session
        logger.info(
            "Created share: %s -> %s (expires: %s)",
            session.file_name,
            token[:8] + "...",
            expires_at or "never",
        )
        return session

    def get_share(self, token: str) -> Optional[ShareSession]:
        """Retrieve a share session by its token.
        
        Args:
            token: The unique download token.
            
        Returns:
            The ShareSession if found and active, None otherwise.
        """
        session = self._active_shares.get(token)
        if session is None:
            return None
        if not session.is_available:
            return None
        return session

    def record_download(
        self,
        token: str,
        ip_address: str = "",
        user_agent: str = "",
        bytes_transferred: int = 0,
        completed: bool = True,
    ) -> Optional[DownloadRecord]:
        """Record a download event for a share session.
        
        Args:
            token: The share token.
            ip_address: Downloader's IP address.
            user_agent: Downloader's browser user agent.
            bytes_transferred: Bytes successfully transferred.
            completed: Whether the download finished.
            
        Returns:
            The DownloadRecord if the share exists, None otherwise.
        """
        session = self._active_shares.get(token)
        if session is None:
            return None

        record = DownloadRecord(
            ip_address=ip_address,
            user_agent=user_agent,
            file_name=session.file_name,
            bytes_transferred=bytes_transferred,
            token=token,
            completed=completed,
        )
        self._history.append(record)

        if completed:
            session.download_count += 1
            logger.info(
                "Download #%d completed: %s by %s",
                session.download_count,
                session.file_name,
                ip_address,
            )

        return record

    def stop_share(self, token: str) -> bool:
        """Stop an active share session.
        
        Args:
            token: The share token to stop.
            
        Returns:
            True if the share was found and stopped, False otherwise.
        """
        session = self._active_shares.get(token)
        if session is None:
            return False
        session.is_active = False
        logger.info("Stopped share: %s (%s)", session.file_name, token[:8] + "...")
        return True

    def stop_all_shares(self) -> int:
        """Stop all active share sessions.
        
        Returns:
            Number of shares that were stopped.
        """
        count = 0
        for session in self._active_shares.values():
            if session.is_active:
                session.is_active = False
                count += 1
        logger.info("Stopped %d active shares", count)
        return count

    def get_history(self) -> list[DownloadRecord]:
        """Return the full download history.
        
        Returns:
            List of all download records, newest first.
        """
        return list(reversed(self._history))

    def get_active_session(self) -> Optional[ShareSession]:
        """Return the currently active share session (if any).
        
        Returns:
            The most recent active ShareSession, or None.
        """
        for session in reversed(list(self._active_shares.values())):
            if session.is_available:
                return session
        return None

    def cleanup(self) -> None:
        """Clean up all resources (temp files, etc.)."""
        self.stop_all_shares()
        if self._temp_dir and self._temp_dir.exists():
            shutil.rmtree(self._temp_dir, ignore_errors=True)
            logger.info("Cleaned up temp directory: %s", self._temp_dir)

    def create_zip_for_folder(self, folder_path: Path) -> Path:
        """Create a temporary zip file for a folder share.
        
        Args:
            folder_path: Path to the folder to zip.
            
        Returns:
            Path to the temporary zip file.
        """
        if self._temp_dir is None:
            self._temp_dir = Path(tempfile.mkdtemp(prefix="quickshare_"))

        zip_path = self._temp_dir / f"{folder_path.name}.zip"
        if zip_path.exists():
            return zip_path

        logger.info("Creating zip for folder: %s", folder_path)
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file in folder_path.rglob("*"):
                if file.is_file():
                    arcname = file.relative_to(folder_path.parent)
                    zf.write(file, arcname)
        
        logger.info("Zip created: %s (%d bytes)", zip_path, zip_path.stat().st_size)
        return zip_path
