"""
HTTP routes and request handler for the benchmark web service.

Layer: routes.py — parse request, call service, format response.
Depends on services.py (never store.py directly).
"""

import json
import os
from http.server import BaseHTTPRequestHandler

from web.services import (
    get_languages,
    get_status,
    load_latest_results,
    start_benchmark,
)

# Path to the static HTML file
_STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_INDEX_HTML = os.path.join(_STATIC_DIR, "index.html")

# Cache the HTML content in memory after first load
_cached_html = None


def load_index_html():
    """Load and cache the index.html template."""
    global _cached_html
    if _cached_html is None:
        with open(_INDEX_HTML, encoding="utf-8") as f:
            _cached_html = f.read()
    return _cached_html


class Handler(BaseHTTPRequestHandler):
    """HTTP request handler for benchmark web service."""

    def _send_json(self, data, status=200, cache=None):
        """Send a JSON response with optional cache headers."""
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        if cache:
            self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_str, cache=None):
        """Send an HTML response with optional cache headers."""
        body = html_str.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if cache:
            self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        """Handle GET requests: /, /api/results, /api/languages, /api/status."""
        path = self.path.split("?")[0]

        if path in ("/", "/index.html"):
            self._send_html(
                load_index_html(), cache="public, max-age=300, s-maxage=600"
            )
            return

        if path == "/api/results":
            data, status = load_latest_results()
            cache = "public, max-age=60, s-maxage=300" if status == 200 else None
            self._send_json(data, status=status, cache=cache)
            return

        if path == "/api/languages":
            self._send_json(
                {"languages": get_languages()},
                cache="public, max-age=300, s-maxage=600",
            )
            return

        if path == "/api/status":
            self._send_json(get_status())
            return

        self._send_json({"error": "not found"}, 404)

    def do_POST(self):
        """Handle POST requests: /api/run."""
        path = self.path.split("?")[0]

        if path == "/api/run":
            result = start_benchmark()
            self._send_json(result)
            return

        self._send_json({"error": "not found"}, 404)

    def log_message(self, format, *args):
        """Suppress default request logging."""
