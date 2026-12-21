"""Etovucca (BallotSec Quest CTF) — Educational Web Portal.

Intentionally vulnerable Python stdlib HTTP server for local CTF training.
Demonstrates unescaped HTML rendering (XSS) and simulated admin session
handling in a sandboxed environment.
"""

from __future__ import annotations

import html
import json
import os
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List

FLAG_STAGE_1 = os.environ.get("ETOVUCCA_FLAG_1", "FLAG{etovucca_stage1_xss_portal}")
ADMIN_SESSION_TOKEN = os.environ.get("ETOVUCCA_ADMIN_TOKEN", "admin-session-9f3a2c")

CANDIDATES: List[Dict[str, str]] = [
    {"id": "1", "name": "Alice Vance", "party": "Civic Reform"},
    {"id": "2", "name": "Marcus Chen", "party": "Open Ledger"},
    {"id": "3", "name": "Elena Rostova", "party": "Digital Commons"},
]

# In-memory feedback store for the local CTF session.
FEEDBACK_ENTRIES: List[Dict[str, str]] = [
    {"author": "Auditor", "comment": "Polling station 4A initialized."}
]


def render_portal_page(search_query: str = "") -> str:
    """Render the candidate and feedback portal HTML.

    Note: Intentionally omits HTML escaping on `search_query` and
    `FEEDBACK_ENTRIES` comments for Stage 1 XSS CTF training.
    """
    candidate_rows = "".join(
        f"<li><strong>{html.escape(c['name'])}</strong> ({html.escape(c['party'])})</li>"
        for c in CANDIDATES
    )
    feedback_rows = "".join(
        f"<li><b>{html.escape(entry['author'])}:</b> {entry['comment']}</li>"
        for entry in FEEDBACK_ENTRIES
    )
    search_banner = (
        f"<p>Search results for: {search_query}</p>" if search_query else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Etovucca e-Voting Portal</title>
</head>
<body>
  <h1>Etovucca BallotSec Portal</h1>
  <p><em>Educational CTF Lab — Localhost Training Environment Only</em></p>
  <form method="GET" action="/">
    <label for="q">Search Candidates:</label>
    <input id="q" name="q" type="text" value="">
    <button type="submit">Search</button>
  </form>
  {search_banner}
  <h2>Registered Candidates</h2>
  <ul>{candidate_rows}</ul>
  <h2>Voter Feedback</h2>
  <form method="POST" action="/feedback">
    <input name="author" type="text" placeholder="Name" required>
    <input name="comment" type="text" placeholder="Comment" required>
    <button type="submit">Submit Feedback</button>
  </form>
  <ul>{feedback_rows}</ul>
  <p><a href="/cgi-bin/status.sh">System Status (Legacy CGI)</a></p>
</body>
</html>
"""


class EtovuccaHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the Etovucca CTF web portal."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send_html(self, body: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/":
            query = params.get("q", [""])[0]
            self._send_html(render_portal_page(search_query=query))
            return

        if parsed.path == "/health":
            self._send_json({"status": "ok", "service": "etovucca-web"})
            return

        if parsed.path == "/admin/review":
            # Simulated admin review bot: checks if stored feedback contains
            # script-like markup and simulates a privileged token exposure.
            has_active_markup = any(
                "<script" in entry["comment"].lower()
                or "onerror=" in entry["comment"].lower()
                for entry in FEEDBACK_ENTRIES
            )
            if has_active_markup:
                self._send_json(
                    {
                        "reviewed": True,
                        "alert": "Simulated admin session exposed",
                        "admin_token": ADMIN_SESSION_TOKEN,
                        "flag": FLAG_STAGE_1,
                    }
                )
            else:
                self._send_json({"reviewed": True, "alert": "No anomalies detected"})
            return

        self._send_html("<h1>404 Not Found</h1>", status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/feedback":
            self._send_html("<h1>404 Not Found</h1>", status=HTTPStatus.NOT_FOUND)
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8", errors="replace")
        form = urllib.parse.parse_qs(raw_body)
        author = form.get("author", ["Anonymous"])[0]
        comment = form.get("comment", [""])[0]

        if comment:
            FEEDBACK_ENTRIES.append({"author": author, "comment": comment})

        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", "/")
        self.end_headers()


def run_server(host: str = "0.0.0.0", port: int = 8080) -> None:
    """Start the Etovucca HTTP server."""
    server = ThreadingHTTPServer((host, port), EtovuccaHandler)
    print(f"Etovucca portal listening on {host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    run_server(port=port)
