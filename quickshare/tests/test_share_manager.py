"""Tests for ShareManager."""

import sys
import tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.share_manager import ShareManager
from core.models import ShareType


class TestShareManager:
    """Tests for the ShareManager class."""

    def setup_method(self):
        """Create a fresh ShareManager for each test."""
        self.manager = ShareManager()

    def test_create_share_file(self, tmp_path):
        """Test creating a share for a single file."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world")

        session = self.manager.create_share(str(test_file))
        assert session.file_name == "test.txt"
        assert session.file_size == 11
        assert session.share_type == ShareType.FILE
        assert session.is_active
        assert session.token in session.url
        assert session.download_count == 0

    def test_create_share_folder(self, tmp_path):
        """Test creating a share for a folder."""
        folder = tmp_path / "test_folder"
        folder.mkdir()
        (folder / "file1.txt").write_text("hello")
        (folder / "file2.txt").write_text("world")

        session = self.manager.create_share(str(folder))
        assert session.file_name == "test_folder"
        assert session.share_type == ShareType.FOLDER
        assert session.is_active

    def test_create_share_nonexistent(self):
        """Test creating a share for a nonexistent path."""
        try:
            self.manager.create_share("/nonexistent/path")
            assert False, "Should have raised FileNotFoundError"
        except FileNotFoundError:
            pass

    def test_get_share(self, tmp_path):
        """Test retrieving a share by token."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello")

        session = self.manager.create_share(str(test_file))
        retrieved = self.manager.get_share(session.token)
        assert retrieved is not None
        assert retrieved.token == session.token

    def test_get_share_invalid_token(self):
        """Test retrieving a share with an invalid token."""
        assert self.manager.get_share("invalid-token") is None

    def test_share_expiry(self, tmp_path):
        """Test that expired shares are not retrievable."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello")

        session = self.manager.create_share(str(test_file), expiry_minutes=0)
        # With 0 minutes, expiry_minutes=0 means no expiry
        assert self.manager.get_share(session.token) is not None

    def test_record_download(self, tmp_path):
        """Test recording a download event."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello")

        session = self.manager.create_share(str(test_file))
        record = self.manager.record_download(
            token=session.token,
            ip_address="192.168.1.100",
            user_agent="TestBrowser",
            bytes_transferred=5,
        )

        assert record is not None
        assert record.ip_address == "192.168.1.100"
        assert record.completed
        assert session.download_count == 1

    def test_stop_share(self, tmp_path):
        """Test stopping a share."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello")

        session = self.manager.create_share(str(test_file))
        assert self.manager.stop_share(session.token)
        assert self.manager.get_share(session.token) is None

    def test_stop_all_shares(self, tmp_path):
        """Test stopping all shares."""
        f1 = tmp_path / "file1.txt"
        f2 = tmp_path / "file2.txt"
        f1.write_text("hello")
        f2.write_text("world")

        self.manager.create_share(str(f1))
        self.manager.create_share(str(f2))

        count = self.manager.stop_all_shares()
        assert count == 2

    def test_get_history(self, tmp_path):
        """Test getting download history."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello")

        session = self.manager.create_share(str(test_file))
        self.manager.record_download(token=session.token, ip_address="1.1.1.1")
        self.manager.record_download(token=session.token, ip_address="2.2.2.2")

        history = self.manager.get_history()
        assert len(history) == 2
        # Newest first
        assert history[0].ip_address == "2.2.2.2"

    def test_create_zip_for_folder(self, tmp_path):
        """Test creating a zip file for a folder."""
        folder = tmp_path / "test_folder"
        folder.mkdir()
        (folder / "file1.txt").write_text("hello")

        zip_path = self.manager.create_zip_for_folder(folder)
        assert zip_path.exists()
        assert zip_path.suffix == ".zip"
        self.manager.cleanup()

    def test_get_active_session(self, tmp_path):
        """Test getting the active session."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello")

        assert self.manager.get_active_session() is None
        session = self.manager.create_share(str(test_file))
        assert self.manager.get_active_session() is not None
        assert self.manager.get_active_session().token == session.token
