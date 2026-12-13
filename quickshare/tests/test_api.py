"""Tests for API routes."""

import sys
from pathlib import Path

import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.share_manager import ShareManager
from security.rate_limiter import RateLimiter
from api.routes import setup_routes


@pytest.fixture
def test_app(tmp_path):
    """Create a test FastAPI app with a share."""
    app = FastAPI()
    share_manager = ShareManager()
    rate_limiter = RateLimiter(max_requests=100, window_seconds=60)
    setup_routes(app, share_manager, rate_limiter)

    # Create a test file and share it
    test_file = tmp_path / "testfile.txt"
    test_file.write_text("Hello, QuickShare QR!")
    share_manager.create_share(
        str(test_file), host="127.0.0.1", port=8080
    )

    return app, share_manager


@pytest.mark.asyncio
async def test_status_endpoint(test_app):
    """Test the /api/status endpoint."""
    app, _ = test_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "active"
        assert data["sharing"] is True
        assert data["file_name"] == "testfile.txt"


@pytest.mark.asyncio
async def test_history_endpoint_empty(test_app):
    """Test the /api/history endpoint with no downloads."""
    app, _ = test_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/history")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0


@pytest.mark.asyncio
async def test_download_file(test_app):
    """Test downloading a file."""
    app, share_manager = test_app
    session = share_manager.get_active_session()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/api/file/{session.token}")
        assert response.status_code == 200
        assert response.content == b"Hello, QuickShare QR!"
        assert "testfile.txt" in response.headers.get("content-disposition", "")


@pytest.mark.asyncio
async def test_download_invalid_token(test_app):
    """Test downloading with an invalid token."""
    app, _ = test_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/file/invalid-token")
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_stop_endpoint(test_app):
    """Test the /api/stop endpoint."""
    app, _ = test_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/stop")
        assert response.status_code == 200
        data = response.json()
        assert data["stopped"] >= 1

        # Status should now be idle
        status = await client.get("/api/status")
        assert status.json()["status"] == "idle"


@pytest.mark.asyncio
async def test_head_download_request(test_app):
    """Test HEAD pre-flight request for downloads (Safari / Android DownloadManager)."""
    app, share_manager = test_app
    session = share_manager.get_active_session()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.head(f"/api/file/{session.token}")
        assert response.status_code == 200
        assert "content-disposition" in response.headers
        assert "content-length" in response.headers
        assert response.content == b""


@pytest.mark.asyncio
async def test_range_download_request(test_app):
    """Test byte range request for partial file download."""
    app, share_manager = test_app
    session = share_manager.get_active_session()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            f"/api/file/{session.token}",
            headers={"range": "bytes=0-4"},
        )
        assert response.status_code == 206
        assert response.content == b"Hello"
        assert response.headers.get("content-range") == f"bytes 0-4/{len('Hello, QuickShare QR!')}"


@pytest.mark.asyncio
async def test_unicode_filename_header(tmp_path):
    """Test file download with unicode/special characters in filename."""
    app = FastAPI()
    share_manager = ShareManager()
    rate_limiter = RateLimiter(max_requests=100, window_seconds=60)
    setup_routes(app, share_manager, rate_limiter)

    unicode_file = tmp_path / "résumé 📄.pdf"
    unicode_file.write_text("PDF content")
    session = share_manager.create_share(str(unicode_file), host="127.0.0.1", port=8080)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/api/file/{session.token}")
        assert response.status_code == 200
        cd_header = response.headers.get("content-disposition", "")
        assert "filename*=UTF-8''" in cd_header

