"""API routes for QuickShare QR.

Defines all FastAPI endpoints for the download page,
file streaming, server status, and transfer history.
"""

from __future__ import annotations

import logging
import mimetypes
from pathlib import Path
from typing import AsyncIterator, Optional
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request, Query, Response
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from core.models import ShareType
from core.share_manager import ShareManager
from security.rate_limiter import RateLimiter
from security.token_manager import TokenManager

logger = logging.getLogger(__name__)

# Constants
CHUNK_SIZE = 1024 * 1024  # 1 MB chunks for streaming
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def setup_routes(
    app: FastAPI,
    share_manager: ShareManager,
    rate_limiter: RateLimiter,
) -> None:
    """Register all API routes on the FastAPI application.
    
    Args:
        app: The FastAPI application instance.
        share_manager: The share manager for accessing shares.
        rate_limiter: The rate limiter for download protection.
    """
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

    @app.get("/", response_class=HTMLResponse)
    async def landing_page(request: Request) -> HTMLResponse:
        """Serve the landing/download page."""
        session = share_manager.get_active_session()
        if session is None:
            return HTMLResponse(
                content="<h1>No active shares</h1><p>Nothing is being shared right now.</p>",
                status_code=404,
            )
        return templates.TemplateResponse(
            "download.html",
            {
                "request": request,
                "file_name": session.file_name,
                "file_size": session.format_file_size(),
                "file_size_bytes": session.file_size,
                "token": session.token,
                "is_folder": session.share_type == ShareType.FOLDER,
                "has_password": session.password_hash is not None,
                "download_count": session.download_count,
            },
        )

    @app.get("/download/{token}")
    async def download_page(request: Request, token: str) -> HTMLResponse:
        """Serve the download page for a specific token."""
        session = share_manager.get_share(token)
        if session is None:
            raise HTTPException(
                status_code=404,
                detail="This download link has expired or does not exist.",
            )
        return templates.TemplateResponse(
            "download.html",
            {
                "request": request,
                "file_name": session.file_name,
                "file_size": session.format_file_size(),
                "file_size_bytes": session.file_size,
                "token": session.token,
                "is_folder": session.share_type == ShareType.FOLDER,
                "has_password": session.password_hash is not None,
                "download_count": session.download_count,
            },
        )

    @app.api_route("/api/file/{token}", methods=["GET", "HEAD"])
    async def download_file(
        request: Request,
        token: str,
        password: Optional[str] = Query(None),
    ) -> Response:
        """Stream the file download or respond to HEAD pre-flight checks.
        
        Uses chunked streaming to handle files of any size
        without loading them entirely into memory. Supports GET and HEAD.
        """
        # Rate limiting
        client_ip = request.client.host if request.client else "unknown"
        if not rate_limiter.is_allowed(client_ip):
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again later.",
            )

        session = share_manager.get_share(token)
        if session is None:
            raise HTTPException(
                status_code=404,
                detail="This download link has expired or does not exist.",
            )

        # Password verification
        if session.password_hash:
            if not password:
                raise HTTPException(
                    status_code=401,
                    detail="Password required.",
                )
            token_mgr = TokenManager()
            if not token_mgr.verify_password(password, session.password_hash):
                raise HTTPException(
                    status_code=403,
                    detail="Incorrect password.",
                )

        # Determine the actual file to serve
        file_path = session.file_path
        file_name = session.file_name
        
        if session.share_type == ShareType.FOLDER:
            # Create zip for folder
            file_path = share_manager.create_zip_for_folder(session.file_path)
            file_name = f"{session.file_name}.zip"

        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found on server.")

        # Detect MIME type
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type is None:
            mime_type = "application/octet-stream"

        file_size = file_path.stat().st_size
        user_agent = request.headers.get("user-agent", "")

        # Format filename safely according to RFC 5987 for all browsers/devices
        ascii_filename = file_name.encode("ascii", "ignore").decode("ascii").replace('"', '\\"')
        if not ascii_filename:
            ascii_filename = "download"
        encoded_filename = quote(file_name)

        headers = {
            "Content-Disposition": f'attachment; filename="{ascii_filename}"; filename*=UTF-8\'\'{encoded_filename}',
            "Content-Length": str(file_size),
            "Accept-Ranges": "bytes",
        }

        # For HEAD requests (sent by Safari & Android DownloadManager before download)
        if request.method == "HEAD":
            return Response(status_code=200, headers=headers, media_type=mime_type)

        # Range request support
        range_header = request.headers.get("range", None)
        start_byte = 0
        end_byte = file_size - 1
        status_code = 200

        if range_header and range_header.startswith("bytes="):
            try:
                range_val = range_header.replace("bytes=", "").split("-")
                start_byte = int(range_val[0]) if range_val[0] else 0
                if len(range_val) > 1 and range_val[1]:
                    end_byte = int(range_val[1])
                status_code = 206
                content_length = (end_byte - start_byte) + 1
                headers["Content-Range"] = f"bytes {start_byte}-{end_byte}/{file_size}"
                headers["Content-Length"] = str(content_length)
            except ValueError:
                pass

        async def file_streamer() -> AsyncIterator[bytes]:
            """Stream file in chunks."""
            bytes_sent = 0
            curr_pos = start_byte
            bytes_to_send = (end_byte - start_byte) + 1
            try:
                with open(file_path, "rb") as f:
                    f.seek(start_byte)
                    while bytes_sent < bytes_to_send:
                        read_len = min(CHUNK_SIZE, bytes_to_send - bytes_sent)
                        chunk = f.read(read_len)
                        if not chunk:
                            break
                        yield chunk
                        bytes_sent += len(chunk)
                # Record successful download
                share_manager.record_download(
                    token=token,
                    ip_address=client_ip,
                    user_agent=user_agent,
                    bytes_transferred=bytes_sent,
                    completed=True,
                )
            except Exception as e:
                logger.error("Streaming error: %s", e)
                share_manager.record_download(
                    token=token,
                    ip_address=client_ip,
                    user_agent=user_agent,
                    bytes_transferred=bytes_sent,
                    completed=False,
                )
                raise

        return StreamingResponse(
            content=file_streamer(),
            status_code=status_code,
            media_type=mime_type,
            headers=headers,
        )

    @app.get("/api/status")
    async def server_status() -> JSONResponse:
        """Return current server status."""
        session = share_manager.get_active_session()
        return JSONResponse({
            "status": "active" if session else "idle",
            "sharing": session is not None,
            "file_name": session.file_name if session else None,
            "file_size": session.file_size if session else 0,
            "download_count": session.download_count if session else 0,
            "is_expired": session.is_expired if session else False,
        })

    @app.post("/api/stop")
    async def stop_sharing() -> JSONResponse:
        """Stop all active shares."""
        count = share_manager.stop_all_shares()
        return JSONResponse({
            "stopped": count,
            "message": f"Stopped {count} active share(s).",
        })

    @app.get("/api/history")
    async def transfer_history() -> JSONResponse:
        """Return the transfer history."""
        history = share_manager.get_history()
        return JSONResponse({
            "total": len(history),
            "records": [
                {
                    "timestamp": record.timestamp.isoformat(),
                    "ip_address": record.ip_address,
                    "file_name": record.file_name,
                    "bytes_transferred": record.bytes_transferred,
                    "completed": record.completed,
                }
                for record in history
            ],
        })
