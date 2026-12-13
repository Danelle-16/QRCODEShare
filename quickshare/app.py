"""QuickShare QR — Main Entry Point.

A cross-platform desktop application for sharing files over
the local network via QR codes. Select a file, generate a QR
code, and let anyone on the same network download it.

Usage:
    python app.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from core.models import AppSettings
from core.share_manager import ShareManager
from core.settings_manager import SettingsManager
from network.ip_detector import IPDetector
from qr.generator import QRGenerator
from security.token_manager import TokenManager
from security.rate_limiter import RateLimiter
from api.server import ServerManager
from api.routes import setup_routes
from ui.main_window import MainWindow
from ui.home_view import HomeView
from ui.sharing_view import SharingView
from ui.settings_view import SettingsView
from ui.styles import get_stylesheet

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("quickshare")


class QuickShareApp:
    """Main application controller.
    
    Coordinates between all components: UI views, server,
    share manager, QR generator, and settings.
    """

    def __init__(self) -> None:
        """Initialize all application components."""
        # Core services
        self._token_manager = TokenManager()
        self._share_manager = ShareManager(self._token_manager)
        self._settings_manager = SettingsManager()
        self._rate_limiter = RateLimiter()
        self._ip_detector = IPDetector()
        self._qr_generator = QRGenerator()
        self._server_manager = ServerManager()

        # UI components
        self._app = QApplication(sys.argv)
        self._app.setApplicationName("QuickShare QR")

        # Apply theme
        settings = self._settings_manager.settings
        self._app.setStyleSheet(get_stylesheet(settings.theme))

        # Create views
        self._home_view = HomeView()
        self._sharing_view = SharingView()
        self._settings_view = SettingsView()

        # Create main window
        self._window = MainWindow()
        self._window.add_view(self._home_view, MainWindow.HOME_VIEW)
        self._window.add_view(self._sharing_view, MainWindow.SHARING_VIEW)
        self._window.add_view(self._settings_view, MainWindow.SETTINGS_VIEW)

        # Load settings into UI
        self._settings_view.load_settings(settings)

        # Connect signals
        self._connect_signals()

        # Polling timer for download count updates
        self._poll_timer = QTimer()
        self._poll_timer.timeout.connect(self._poll_downloads)
        self._poll_timer.setInterval(2000)  # Check every 2 seconds

    def _connect_signals(self) -> None:
        """Connect all signals between components."""
        self._home_view.share_requested.connect(self._start_sharing)
        self._sharing_view.stop_requested.connect(self._stop_sharing)
        self._settings_view.settings_changed.connect(self._on_settings_changed)

    def _start_sharing(self, file_path: str) -> None:
        """Start sharing a file or folder.
        
        Args:
            file_path: Absolute path to the file/folder to share.
        """
        settings = self._settings_manager.settings
        local_ip = self._ip_detector.get_local_ipv4()
        port = settings.port

        # Determine password
        password = None
        if settings.password_enabled and settings.default_password:
            password = settings.default_password

        try:
            # Create the share session
            session = self._share_manager.create_share(
                file_path=file_path,
                host=local_ip,
                port=port,
                expiry_minutes=settings.expiry_minutes,
                max_downloads=settings.max_downloads,
                password=password,
            )

            # Setup and start the server
            app = self._server_manager.create_app()
            setup_routes(app, self._share_manager, self._rate_limiter)
            self._server_manager.start(host="0.0.0.0", port=port)

            # Generate QR code
            qr_bytes = self._qr_generator.generate_qr_bytes(session.url)

            # Update the sharing view
            self._sharing_view.set_sharing_info(
                qr_bytes=qr_bytes,
                url=session.url,
                ip=local_ip,
                port=port,
                file_name=session.file_name,
                expires_at=session.expires_at,
            )

            # Switch to sharing view
            self._window.switch_view(MainWindow.SHARING_VIEW)

            # Start polling for download updates
            self._poll_timer.start()

            logger.info(
                "Sharing started: %s at %s",
                session.file_name,
                session.url,
            )

        except FileNotFoundError as e:
            logger.error("File not found: %s", e)
        except Exception as e:
            logger.error("Failed to start sharing: %s", e)

    def _stop_sharing(self) -> None:
        """Stop the active sharing session."""
        self._poll_timer.stop()
        self._server_manager.stop()
        self._share_manager.stop_all_shares()
        self._sharing_view.reset()
        self._home_view.reset()
        self._window.switch_view(MainWindow.HOME_VIEW)
        logger.info("Sharing stopped")

    def _poll_downloads(self) -> None:
        """Poll for download count changes."""
        session = self._share_manager.get_active_session()
        if session:
            self._sharing_view.update_download_count(session.download_count)
        else:
            # Session may have expired
            self._stop_sharing()

    def _on_settings_changed(self, settings: AppSettings) -> None:
        """Handle settings changes from the settings view.
        
        Args:
            settings: The updated settings.
        """
        # Update theme
        old_theme = self._settings_manager.settings.theme
        self._settings_manager._settings = settings
        self._settings_manager.save()

        if settings.theme != old_theme:
            self._app.setStyleSheet(get_stylesheet(settings.theme))

        logger.info("Settings updated")

    def run(self) -> int:
        """Run the application event loop.
        
        Returns:
            Exit code from the application.
        """
        self._window.show()
        logger.info("QuickShare QR started")
        try:
            return self._app.exec()
        finally:
            self._cleanup()

    def _cleanup(self) -> None:
        """Clean up all resources on exit."""
        self._poll_timer.stop()
        self._server_manager.stop()
        self._share_manager.cleanup()
        logger.info("QuickShare QR exited cleanly")


def main() -> None:
    """Application entry point."""
    app = QuickShareApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()
