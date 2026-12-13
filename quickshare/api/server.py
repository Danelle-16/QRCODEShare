"""FastAPI server manager for QuickShare QR.

Manages the Uvicorn HTTP server lifecycle in a background thread,
ensuring it doesn't block the PySide6 GUI event loop.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

logger = logging.getLogger(__name__)

# Paths for templates and static files
BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"


class ServerManager:
    """Manages the FastAPI + Uvicorn server lifecycle.
    
    Runs the server in a background thread so the PySide6
    event loop remains unblocked.
    """

    def __init__(self) -> None:
        """Initialize the server manager."""
        self._app: Optional[FastAPI] = None
        self._server: Optional[uvicorn.Server] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running: bool = False
        self._host: str = "0.0.0.0"
        self._port: int = 8080

    @property
    def is_running(self) -> bool:
        """Check if the server is currently running."""
        return self._is_running

    @property
    def app(self) -> Optional[FastAPI]:
        """Return the FastAPI application instance."""
        return self._app

    @property
    def host(self) -> str:
        """Return the server host."""
        return self._host

    @property
    def port(self) -> int:
        """Return the server port."""
        return self._port

    def create_app(self) -> FastAPI:
        """Create and configure the FastAPI application.
        
        Returns:
            Configured FastAPI application instance.
        """
        app = FastAPI(
            title="QuickShare QR",
            description="Local network file sharing via QR codes",
            version="1.0.0",
            docs_url=None,  # Disable docs in production
            redoc_url=None,
        )

        # Allow all origins (local network sharing)
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # Mount static files
        if STATIC_DIR.exists():
            app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

        self._app = app
        return app

    def start(self, host: str = "0.0.0.0", port: int = 8080) -> None:
        """Start the server in a background thread.
        
        Args:
            host: Host address to bind to.
            port: Port number to listen on.
        """
        if self._is_running:
            logger.warning("Server is already running")
            return

        self._host = host
        self._port = port

        if self._app is None:
            self.create_app()

        config = uvicorn.Config(
            app=self._app,
            host=host,
            port=port,
            log_level="warning",
            access_log=False,
        )
        self._server = uvicorn.Server(config)
        self._server.install_signal_handlers = lambda *args, **kwargs: None

        self._thread = threading.Thread(
            target=self._run_server,
            daemon=True,
            name="quickshare-server",
        )
        self._thread.start()
        self._is_running = True
        logger.info("Server started on %s:%d", host, port)

    def _run_server(self) -> None:
        """Run the uvicorn server (called in background thread)."""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self._server.serve())
        except Exception as e:
            logger.error("Server error: %s", e)
        finally:
            self._is_running = False

    def stop(self) -> None:
        """Stop the running server gracefully."""
        if not self._is_running or self._server is None:
            return

        logger.info("Stopping server...")
        self._server.should_exit = True

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

        self._is_running = False
        self._server = None
        self._thread = None
        logger.info("Server stopped")

    def get_templates(self) -> Jinja2Templates:
        """Create Jinja2 template renderer.
        
        Returns:
            Configured Jinja2Templates instance.
        """
        return Jinja2Templates(directory=str(TEMPLATES_DIR))
