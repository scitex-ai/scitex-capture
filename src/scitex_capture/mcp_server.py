#!/usr/bin/env python3
# Timestamp: "2025-10-17 03:24:58 (ywatanabe)"
# File: /home/ywatanabe/proj/scitex-code/src/scitex/capture/mcp_server.py
# ----------------------------------------
from __future__ import annotations

import os

__FILE__ = "./src/scitex/capture/mcp_server.py"
__DIR__ = os.path.dirname(__FILE__)
# ----------------------------------------

"""MCP Server for SciTeX Capture - Screen Capture for Python.

.. deprecated::
    This standalone server is deprecated. Use the unified scitex MCP server:
    CLI: scitex serve
    Python: from scitex.mcp_server import run_server

Provides screenshot capture capabilities via Model Context Protocol.
"""

import warnings

warnings.warn(
    "scitex.capture.mcp_server is deprecated. Use 'scitex serve' or "
    "'from scitex.mcp_server import run_server' for the unified MCP server.",
    DeprecationWarning,
    stacklevel=2,
)

import asyncio
import base64
import contextlib
import io
import shutil
import sys
from datetime import datetime
from pathlib import Path

import scitex_logging as slogging

try:
    import anyio
    from mcp import types
    from mcp.server import NotificationOptions, Server
    from mcp.server.lowlevel.helper_types import ReadResourceContents
    from mcp.server.models import InitializationOptions
    from mcp.server.stdio import stdio_server

    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False

import scitex_capture as capture

from ._paths import get_screenshots_dir
from .capture import no_screen_reason

log = slogging.getLogger(__name__)

# Legacy on-disk location, kept only so historical screenshots can be
# migrated forward on first run.
LEGACY_CAPTURE_DIR = Path.home() / ".cache" / "cammy"


def get_capture_dir() -> Path:
    """
    Get the screenshot capture directory.

    Returns the canonical
    ``$SCITEX_DIR/capture/runtime/screenshots/`` location and migrates
    any leftover files from the legacy ``~/.cache/cammy`` cache on
    first call. The return value (the directory where screenshots
    land) is the same logical thing it has always been — only the
    on-disk layout moved beneath ``runtime/screenshots/``.
    """
    new_dir = get_screenshots_dir()
    old_dir = LEGACY_CAPTURE_DIR

    # Migrate from old location if exists and new is empty
    if old_dir.exists():
        new_screenshots = list(new_dir.glob("*.jpg"))
        if not new_screenshots or len(new_screenshots) == 0:
            # Move files from old to new location
            try:
                for img in old_dir.glob("*.jpg"):
                    shutil.move(str(img), str(new_dir / img.name))
                log.info(f"Migrated screenshots from {old_dir} to {new_dir}")
            except Exception as e:
                log.warning(f"Could not migrate some files: {e}")

    return new_dir


class CaptureServer:
    def __init__(self):
        self.server = Server("scitex-capture-server")
        self.monitoring_active = False
        self.monitoring_worker = None
        self.setup_handlers()

    def setup_handlers(self):
        @self.server.list_tools()
        async def handle_list_tools():
            from ._mcp.tool_schemas import get_tool_schemas

            return get_tool_schemas()

        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict):
            if name == "capture_screenshot":
                return await self.capture_screenshot(**arguments)
            elif name == "start_monitoring":
                return await self.start_monitoring(**arguments)
            elif name == "stop_monitoring":
                return await self.stop_monitoring()
            elif name == "get_monitoring_status":
                return await self.get_monitoring_status()
            elif name == "analyze_screenshot":
                return await self.analyze_screenshot(**arguments)
            elif name == "list_recent_screenshots":
                return await self.list_recent_screenshots(**arguments)
            elif name == "clear_cache":
                return await self.clear_cache(**arguments)
            elif name == "create_gif":
                return await self.create_gif(**arguments)
            elif name == "list_sessions":
                return await self.list_sessions(**arguments)
            elif name == "get_info":
                return await self.get_info_tool()
            elif name == "list_windows":
                return await self.list_windows_tool()
            elif name == "capture_window":
                return await self.capture_window_tool(**arguments)
            else:
                raise ValueError(f"Unknown tool: {name}")

        # Provide screenshots as resources
        @self.server.list_resources()
        async def handle_list_resources():
            cache_dir = get_capture_dir()
            if not cache_dir.exists():
                return []

            resources = []
            # Get last 20 screenshots, sorted by modification time
            screenshots = sorted(
                cache_dir.glob("*.jpg"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )[:20]

            for img_file in screenshots:
                # Parse category from filename
                category = (
                    "stdout"
                    if "-stdout.jpg" in img_file.name
                    else ("stderr" if "-stderr.jpg" in img_file.name else "unknown")
                )

                mtime = datetime.fromtimestamp(img_file.stat().st_mtime)
                resources.append(
                    types.Resource(
                        uri=f"screenshot://{img_file.name}",
                        name=img_file.name,
                        description=f"{category} screenshot from {mtime.strftime('%Y-%m-%d %H:%M:%S')}",
                        mimeType="image/jpeg",
                    )
                )
            return resources

        @self.server.read_resource()
        async def handle_read_resource(uri):
            # Compare whole URIs: the client's URL type lower-cases file names
            for img_file in get_capture_dir().glob("*.jpg"):
                if str(types.AnyUrl(f"screenshot://{img_file.name}")) == str(uri):
                    return [
                        ReadResourceContents(
                            content=img_file.read_bytes(), mime_type="image/jpeg"
                        )
                    ]
            raise ValueError(f"Screenshot not found: {uri}")

    async def capture_screenshot(
        self,
        message=None,
        monitor_id=0,
        all=False,
        app=None,
        url=None,
        quality=85,
        return_base64=False,
    ):
        """Capture a screenshot - monitor, window, browser, or everything."""
        try:
            # Run in thread pool since capture is sync
            loop = asyncio.get_event_loop()

            # Use capture.snap which now handles all, app, url parameters
            def do_capture():
                return capture.snap(
                    message=message,
                    quality=quality,
                    monitor_id=monitor_id,
                    all=all,
                    app=app,
                    url=url,
                    verbose=True,
                )

            path = await loop.run_in_executor(None, do_capture)

            if not path:
                return {
                    "success": False,
                    "error": "Failed to capture screenshot: "
                    + (no_screen_reason() or "see the server's standard error"),
                }

            # Determine category from filename
            category = "stderr" if "-stderr.jpg" in path else "stdout"

            result = {
                "success": True,
                "path": path,
                "category": category,
                "message": f"Screenshot saved to {path}",
                "timestamp": datetime.now().isoformat(),
            }

            if return_base64 and path:
                with open(path, "rb") as f:
                    result["base64"] = base64.b64encode(f.read()).decode()

            return result

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def start_monitoring(
        self,
        interval=1.0,
        monitor_id=0,
        capture_all=False,
        output_dir=None,
        quality=60,
        verbose=True,
    ):
        """Start continuous monitoring."""
        if self.monitoring_active:
            return {"success": False, "message": "Monitoring already active"}

        try:
            loop = asyncio.get_event_loop()

            # Use a lambda to pass the monitor parameters correctly
            def start_with_monitor():
                return capture.start_monitor(
                    output_dir=output_dir or str(get_screenshots_dir()),
                    interval=interval,
                    jpeg=True,
                    quality=quality,
                    on_capture=None,
                    on_error=None,
                    verbose=verbose,
                    monitor_id=monitor_id,
                    capture_all=capture_all,
                )

            self.monitoring_worker = await loop.run_in_executor(
                None, start_with_monitor
            )

            self.monitoring_active = True

            return {
                "success": True,
                "message": f"Started monitoring with {interval}s interval on monitor {monitor_id}",
                "output_dir": output_dir or str(get_screenshots_dir()),
                "interval": interval,
                "monitor_id": monitor_id,
                "capture_all": capture_all,
                "quality": quality,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def stop_monitoring(self):
        """Stop continuous monitoring."""
        if not self.monitoring_active:
            return {"success": False, "message": "Monitoring not active"}

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, capture.stop)

            # Get stats from worker
            stats = {}
            if self.monitoring_worker:
                stats = {
                    "screenshots_taken": self.monitoring_worker.screenshot_count,
                    "session_id": self.monitoring_worker.session_id,
                    "output_dir": str(self.monitoring_worker.output_dir),
                }

            self.monitoring_active = False
            self.monitoring_worker = None

            return {"success": True, "message": "Monitoring stopped", **stats}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_monitoring_status(self):
        """Get monitoring status."""
        status = {
            "active": self.monitoring_active,
            "cache_dir": str(get_capture_dir()),
        }

        if self.monitoring_active and self.monitoring_worker:
            status.update(
                {
                    "screenshots_taken": self.monitoring_worker.screenshot_count,
                    "session_id": self.monitoring_worker.session_id,
                    "interval": self.monitoring_worker.interval_sec,
                    "output_dir": str(self.monitoring_worker.output_dir),
                    "running": self.monitoring_worker.running,
                }
            )

        # Get cache size
        cache_dir = get_capture_dir()
        if cache_dir.exists():
            total_size = sum(f.stat().st_size for f in cache_dir.glob("*.jpg"))
            status["cache_size_mb"] = round(total_size / (1024 * 1024), 2)
            status["screenshot_count"] = len(list(cache_dir.glob("*.jpg")))

        return status

    async def analyze_screenshot(self, path: str):
        """Analyze screenshot for errors/warnings."""
        try:
            # Use scitex.capture's internal detection
            from .utils import _detect_category

            loop = asyncio.get_event_loop()
            category = await loop.run_in_executor(None, _detect_category, path)

            # Get file info
            path_obj = Path(path)
            if not path_obj.exists():
                return {"success": False, "error": f"File not found: {path}"}

            return {
                "success": True,
                "path": path,
                "category": category,
                "is_error": category == "stderr",
                "size_kb": round(path_obj.stat().st_size / 1024, 2),
                "modified": datetime.fromtimestamp(
                    path_obj.stat().st_mtime
                ).isoformat(),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_recent_screenshots(self, limit=10, category="all"):
        """List recent screenshots from cache."""
        try:
            cache_dir = get_capture_dir()
            if not cache_dir.exists():
                return {
                    "success": True,
                    "screenshots": [],
                    "message": "Cache directory does not exist",
                }

            # Get all screenshots
            screenshots = list(cache_dir.glob("*.jpg"))

            # Filter by category if specified
            if category == "stdout":
                screenshots = [s for s in screenshots if "-stdout.jpg" in s.name]
            elif category == "stderr":
                screenshots = [s for s in screenshots if "-stderr.jpg" in s.name]

            # Sort by modification time (newest first)
            screenshots.sort(key=lambda p: p.stat().st_mtime, reverse=True)

            # Limit results
            screenshots = screenshots[:limit]

            # Build result
            result_list = []
            for screenshot in screenshots:
                cat = "stderr" if "-stderr.jpg" in screenshot.name else "stdout"
                result_list.append(
                    {
                        "filename": screenshot.name,
                        "path": str(screenshot),
                        "category": cat,
                        "size_kb": round(screenshot.stat().st_size / 1024, 2),
                        "modified": datetime.fromtimestamp(
                            screenshot.stat().st_mtime
                        ).isoformat(),
                    }
                )

            return {
                "success": True,
                "screenshots": result_list,
                "count": len(result_list),
                "total_in_cache": len(list(cache_dir.glob("*.jpg"))),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def clear_cache(self, max_size_gb=1.0, clear_all=False):
        """Clear or manage cache size."""
        try:
            cache_dir = get_capture_dir()
            if not cache_dir.exists():
                return {
                    "success": True,
                    "message": "Cache directory does not exist",
                }

            if clear_all:
                # Remove all screenshots
                removed = 0
                for screenshot in cache_dir.glob("*.jpg"):
                    try:
                        screenshot.unlink()
                        removed += 1
                    except:
                        pass

                return {
                    "success": True,
                    "message": f"Removed {removed} screenshots",
                    "removed_count": removed,
                }
            else:
                # Use scitex.capture's cache management
                from .utils import _manage_cache_size

                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None, _manage_cache_size, cache_dir, max_size_gb
                )

                # Get new cache size
                total_size = sum(f.stat().st_size for f in cache_dir.glob("*.jpg"))

                return {
                    "success": True,
                    "message": f"Cache managed to stay under {max_size_gb}GB",
                    "cache_size_mb": round(total_size / (1024 * 1024), 2),
                    "max_size_gb": max_size_gb,
                }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def create_gif(
        self,
        session_id=None,
        image_paths=None,
        pattern=None,
        output_path=None,
        duration=0.5,
        optimize=True,
        max_frames=None,
    ):
        """Create GIF from screenshots."""
        try:
            from .gif import GifCreator

            creator = GifCreator()
            loop = asyncio.get_event_loop()

            screenshots_dir = str(get_screenshots_dir())

            # Determine which creation method to use
            if session_id:
                if session_id == "latest":
                    # Use most recent session
                    result_path = await loop.run_in_executor(
                        None,
                        creator.create_gif_from_recent_session,
                        screenshots_dir,
                        duration,
                        optimize,
                        max_frames,
                    )
                else:
                    # Use specific session
                    result_path = await loop.run_in_executor(
                        None,
                        creator.create_gif_from_session,
                        session_id,
                        output_path,
                        screenshots_dir,
                        duration,
                        optimize,
                        max_frames,
                    )
            elif image_paths:
                # Use specific image paths
                if not output_path:
                    from ._paths import get_gifs_dir

                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    output_path = str(
                        get_gifs_dir() / f"custom_gif_{timestamp}.gif"
                    )

                result_path = await loop.run_in_executor(
                    None,
                    creator.create_gif_from_files,
                    image_paths,
                    output_path,
                    duration,
                    optimize,
                )
            elif pattern:
                # Use glob pattern
                result_path = await loop.run_in_executor(
                    None,
                    creator.create_gif_from_pattern,
                    pattern,
                    output_path,
                    duration,
                    optimize,
                    max_frames,
                )
            else:
                return {
                    "success": False,
                    "error": "Must specify either session_id, image_paths, or pattern",
                }

            if result_path:
                # Get file info
                path_obj = Path(result_path)
                file_size = path_obj.stat().st_size / 1024  # KB

                return {
                    "success": True,
                    "path": result_path,
                    "size_kb": round(file_size, 2),
                    "message": f"GIF created successfully: {result_path}",
                    "duration_per_frame": duration,
                    "optimized": optimize,
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to create GIF - no suitable images found",
                }

        except ImportError:
            return {
                "success": False,
                "error": "PIL (Pillow) is required for GIF creation. Install with: pip install Pillow",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_sessions(self, limit=10):
        """List available monitoring sessions."""
        try:
            from .gif import GifCreator

            creator = GifCreator()
            loop = asyncio.get_event_loop()

            sessions = await loop.run_in_executor(
                None, creator.get_recent_sessions, str(get_screenshots_dir())
            )

            # Limit results
            sessions = sessions[:limit]

            # Get details for each session
            session_details = []
            cache_dir = get_capture_dir()

            for session_id in sessions:
                # Count screenshots in session
                jpg_files = list(cache_dir.glob(f"{session_id}_*.jpg"))
                png_files = list(cache_dir.glob(f"{session_id}_*.png"))

                if not jpg_files and not png_files:
                    continue

                files = jpg_files + png_files
                files.sort()

                if files:
                    # Get session info
                    first_file = files[0]
                    last_file = files[-1]
                    total_size = sum(f.stat().st_size for f in files)

                    session_details.append(
                        {
                            "session_id": session_id,
                            "screenshot_count": len(files),
                            "first_screenshot": first_file.name,
                            "last_screenshot": last_file.name,
                            "total_size_kb": round(total_size / 1024, 2),
                            "start_time": datetime.fromtimestamp(
                                first_file.stat().st_mtime
                            ).isoformat(),
                            "end_time": datetime.fromtimestamp(
                                last_file.stat().st_mtime
                            ).isoformat(),
                        }
                    )

            return {
                "success": True,
                "sessions": session_details,
                "count": len(session_details),
                "message": f"Found {len(session_details)} monitoring sessions",
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_info_tool(self):
        """Enumerate all monitors and virtual desktops."""
        try:
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(None, capture.get_info)
            if "error" in info:
                return {"success": False, "error": info["error"]}

            return {
                "success": True,
                "monitors": info.get("Monitors", {}),
                "virtual_desktops": info.get("VirtualDesktops", {}),
                "windows": info.get("Windows", {}),
                "timestamp": info.get("Timestamp", ""),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_windows_tool(self):
        """List all visible windows."""
        try:
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(None, capture.get_info)
            if "error" in info:
                return {"success": False, "error": info["error"]}

            windows = info.get("Windows", {})
            window_list = windows.get("Details", [])

            # Format for easy use
            formatted_windows = []
            for win in window_list:
                formatted_windows.append(
                    {
                        "handle": win.get("Handle"),
                        "title": win.get("Title"),
                        "process_name": win.get("ProcessName"),
                        "process_id": win.get("ProcessId"),
                    }
                )

            return {
                "success": True,
                "windows": formatted_windows,
                "count": len(formatted_windows),
                "visible_count": windows.get("VisibleCount", 0),
                "message": f"Found {len(formatted_windows)} windows on current virtual desktop",
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def capture_window_tool(
        self, window_handle: int, output_path: str = None, quality: int = 85
    ):
        """Capture a specific window by handle."""
        try:
            loop = asyncio.get_event_loop()
            path = await loop.run_in_executor(
                None, capture.capture_window, window_handle, output_path
            )

            if path:
                return {
                    "success": True,
                    "path": path,
                    "window_handle": window_handle,
                    "message": f"Window captured to {path}",
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to capture window {window_handle}",
                }
        except Exception as e:
            return {"success": False, "error": str(e)}


async def _run_server():
    """Run the MCP server (internal).

    Standard output carries the protocol and nothing else: anything that code
    called by a tool prints goes to standard error instead.
    """
    server = CaptureServer()
    protocol_out = anyio.wrap_file(
        io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    )
    with contextlib.redirect_stdout(sys.stderr):
        await _serve(server, protocol_out)


async def _serve(server, protocol_out):
    async with stdio_server(stdout=protocol_out) as (read_stream, write_stream):
        await server.server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="scitex-capture",
                server_version=capture.__version__,
                capabilities=server.server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


def main():
    """Main entry point for the MCP server."""
    if not MCP_AVAILABLE:
        log.error(
            "The MCP server needs the 'mcp' package: "
            "pip install 'scitex-capture[mcp]'"
        )
        sys.exit(1)

    asyncio.run(_run_server())


if __name__ == "__main__":
    main()

# EOF
