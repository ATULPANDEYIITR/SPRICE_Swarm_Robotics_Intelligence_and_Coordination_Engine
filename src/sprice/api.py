"""Small, dependency-free HTTP API and static dashboard server."""

from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from .analytics import build_analytics
from .engine import SwarmEngine
from .models import Position, Robot, Task

MAX_BODY_BYTES = 8_192


def make_handler(engine: SwarmEngine, web_directory: Path | None = None) -> type[BaseHTTPRequestHandler]:
    """Create a handler bound to one in-memory engine instance."""
    static_root = (web_directory or Path(__file__).with_name("web")).resolve()
    allowed_assets = {"/": "index.html", "/index.html": "index.html", "/app.css": "app.css", "/app.js": "app.js"}

    class SpriceHandler(BaseHTTPRequestHandler):
        server_version = "SPRICE"
        sys_version = ""

        def log_message(self, format_string: str, *args: Any) -> None:
            # Keep the standard access log, but omit the Python implementation banner.
            super().log_message(format_string, *args)

        def _security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("Cache-Control", "no-store")

        def _json(self, status: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict[str, object]:
            content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                raise ValueError("Content-Type must be application/json.")
            raw_length = self.headers.get("Content-Length")
            if raw_length is None:
                raise ValueError("Content-Length is required.")
            try:
                length = int(raw_length)
            except ValueError as exc:
                raise ValueError("Content-Length must be an integer.") from exc
            if length < 1 or length > MAX_BODY_BYTES:
                raise ValueError(f"Request body must be between 1 and {MAX_BODY_BYTES} bytes.")
            try:
                value = json.loads(self.rfile.read(length))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ValueError("Request body must be valid UTF-8 JSON.") from exc
            if not isinstance(value, dict):
                raise ValueError("Request body must be a JSON object.")
            return value

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            parsed = urlsplit(self.path)
            path = parsed.path
            if path == "/api/health":
                self._json(200, {"status": "ok", "service": "sprice", "version": "0.1.0"})
                return
            if path == "/api/state":
                self._json(200, engine.snapshot())
                return
            if path == "/api/analytics":
                self._json(200, build_analytics(engine.snapshot()))
                return
            if path == "/api/events":
                try:
                    query = parse_qs(parsed.query, keep_blank_values=True)
                    raw_limit = query.get("limit", ["20"])
                    if len(raw_limit) != 1:
                        raise ValueError("limit must be supplied at most once.")
                    limit = int(raw_limit[0])
                    self._json(200, {"events": engine.recent_events(limit), "limit": limit})
                except (TypeError, ValueError) as exc:
                    self._json(400, {"error": str(exc) or "limit must be an integer between 1 and 100."})
                return
            asset = allowed_assets.get(path)
            if asset is None:
                self._json(404, {"error": "Resource not found."})
                return
            file_path = (static_root / asset).resolve()
            if file_path.parent != static_root or not file_path.is_file():
                self._json(404, {"error": "Dashboard asset not found."})
                return
            body = file_path.read_bytes()
            content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            path = urlsplit(self.path).path
            try:
                segments = [unquote(segment) for segment in path.split("/") if segment]
                if len(segments) == 4 and segments[0:2] == ["api", "tasks"] and segments[3] == "cancel":
                    try:
                        task = engine.cancel_task(segments[2])
                    except LookupError as exc:
                        self._json(404, {"error": str(exc)})
                        return
                    self._json(200, {"task": task, "state": engine.snapshot()})
                    return
                if path == "/api/step":
                    data = self._read_json()
                    steps = data.get("steps", 1)
                    if isinstance(steps, bool) or not isinstance(steps, int):
                        raise ValueError("steps must be an integer between 1 and 100.")
                    self._json(200, engine.step(steps))
                    return
                if path == "/api/reset":
                    self._read_json_optional()
                    self._json(200, engine.reset_demo())
                    return
                if path == "/api/robots":
                    data = self._read_json()
                    robot = Robot(
                        id=data.get("id"),
                        position=Position(data.get("x"), data.get("y")),
                        battery_percent=data.get("battery_percent", 100),
                        max_payload=data.get("max_payload", 10),
                    )
                    engine.add_robot(robot)
                    self._json(201, {"robot": robot.as_dict(), "state": engine.snapshot()})
                    return
                if path == "/api/tasks":
                    data = self._read_json()
                    task = Task(
                        id=data.get("id"),
                        position=Position(data.get("x"), data.get("y")),
                        payload=data.get("payload", 1),
                        priority=data.get("priority", 5),
                    )
                    engine.add_task(task)
                    self._json(201, {"task": task.as_dict(), "state": engine.snapshot()})
                    return
                self._json(404, {"error": "Resource not found."})
            except (ValueError, TypeError, KeyError) as exc:
                self._json(400, {"error": str(exc)})

        def _read_json_optional(self) -> dict[str, object]:
            # Reset accepts an empty body for simple browser clients, or a JSON object.
            if int(self.headers.get("Content-Length", "0") or "0") == 0:
                return {}
            return self._read_json()

        def do_OPTIONS(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            self._json(405, {"error": "CORS preflight is not enabled; use the same origin."})

    return SpriceHandler


def serve(engine: SwarmEngine, host: str = "127.0.0.1", port: int = 8080) -> None:
    """Serve the local dashboard and API until interrupted."""
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535.")
    server = ThreadingHTTPServer((host, port), make_handler(engine))
    server.daemon_threads = True
    print(f"SPRICE dashboard: http://{host}:{server.server_address[1]}")
    print("Press Ctrl+C to stop. The default bind address is local-only.")
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        print("\nStopping SPRICE server...")
    finally:
        server.server_close()
