"""Unit tests for Etovucca (BallotSec Quest CTF).

Runs locally without Docker or network sockets using Python's built-in unittest.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from typing import Dict, Tuple

from app.web.server import EtovuccaHandler, FEEDBACK_ENTRIES

REPO_ROOT = Path(__file__).resolve().parent.parent


class _InMemoryHandler(EtovuccaHandler):
    """Test harness that invokes EtovuccaHandler without opening a TCP socket."""

    def __init__(
        self,
        method: str,
        path: str,
        body: bytes = b"",
    ) -> None:
        self.command = method
        self.path = path
        self.request_version = "HTTP/1.1"
        self.headers = {"Content-Length": str(len(body))}
        self.rfile = io.BytesIO(body)
        self.wfile = io.BytesIO()
        self.response_status = 0
        self.response_headers: Dict[str, str] = {}
        self.close_connection = True

    def send_response(self, code: int, message: str | None = None) -> None:
        self.response_status = int(code)

    def send_header(self, keyword: str, value: str) -> None:
        self.response_headers[keyword.lower()] = value

    def end_headers(self) -> None:
        pass


def _dispatch(method: str, path: str, body: bytes = b"") -> Tuple[int, Dict[str, str], str]:
    handler = _InMemoryHandler(method, path, body)
    if method == "GET":
        handler.do_GET()
    elif method == "POST":
        handler.do_POST()
    else:
        raise ValueError(f"Unsupported method: {method}")
    return (
        handler.response_status,
        handler.response_headers,
        handler.wfile.getvalue().decode("utf-8"),
    )


class TestEtovuccaWebPortal(unittest.TestCase):
    """Verify the Stage 1 web portal routing and XSS lab behavior."""

    def setUp(self) -> None:
        FEEDBACK_ENTRIES[:] = [
            {"author": "Auditor", "comment": "Polling station 4A initialized."}
        ]

    def test_health_endpoint(self) -> None:
        status, _, body = _dispatch("GET", "/health")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "etovucca-web")

    def test_reflected_xss_in_search_query(self) -> None:
        marker = "<span data-ctf='reflected'>probe</span>"
        encoded = urllib.parse.quote(marker)
        status, _, body = _dispatch("GET", f"/?q={encoded}")
        self.assertEqual(status, 200)
        self.assertIn(marker, body)

    def test_stored_xss_triggers_admin_review_leak(self) -> None:
        payload = urllib.parse.urlencode(
            {"author": "Tester", "comment": "<script>/* xss-probe */</script>"}
        ).encode("utf-8")
        status, headers, _ = _dispatch("POST", "/feedback", body=payload)
        self.assertEqual(status, 303)
        self.assertEqual(headers.get("location"), "/")

        review_status, _, review_body = _dispatch("GET", "/admin/review")
        self.assertEqual(review_status, 200)
        data = json.loads(review_body)
        self.assertTrue(data["reviewed"])
        self.assertIn("admin_token", data)
        self.assertIn("flag", data)


class TestEtovuccaBuildAndArtifacts(unittest.TestCase):
    """Verify C source compilation, shell scripts, and Docker configuration."""

    def test_shell_scripts_syntax(self) -> None:
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash not available")
        scripts = [
            REPO_ROOT / "app" / "cgi-bin" / "status.sh",
            REPO_ROOT / "app" / "scripts" / "delegate_tally.sh",
        ]
        for script in scripts:
            self.assertTrue(script.exists(), f"Missing {script}")
            result = subprocess.run(
                [bash, "-n", str(script)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                result.returncode, 0, f"Syntax error in {script}: {result.stderr}"
            )

    def test_tally_audit_compiles_and_runs(self) -> None:
        compiler = shutil.which("gcc") or shutil.which("clang")
        src = REPO_ROOT / "app" / "src" / "tally_audit.c"
        makefile = REPO_ROOT / "app" / "src" / "Makefile"
        self.assertTrue(src.exists())
        self.assertTrue(makefile.exists())

        makefile_text = makefile.read_text(encoding="utf-8")
        self.assertIn("-fno-stack-protector", makefile_text)
        self.assertIn("-z execstack", makefile_text)
        self.assertIn("-no-pie", makefile_text)

        if not compiler:
            self.skipTest("No C compiler available")

        with tempfile.TemporaryDirectory() as tmpdir:
            out_bin = os.path.join(tmpdir, "tally_audit")
            compile_res = subprocess.run(
                [compiler, "-Wall", "-Wextra", str(src), "-o", out_bin],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                compile_res.returncode,
                0,
                f"Compilation failed: {compile_res.stderr}",
            )

            run_res = subprocess.run(
                [out_bin, "batch-01"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(run_res.returncode, 0)
            self.assertIn("Processing election batch: batch-01", run_res.stdout)

    def test_docker_compose_and_dockerfile_structure(self) -> None:
        dockerfile = REPO_ROOT / "Dockerfile"
        compose = REPO_ROOT / "docker-compose.yml"
        self.assertTrue(dockerfile.exists())
        self.assertTrue(compose.exists())

        compose_text = compose.read_text(encoding="utf-8")
        self.assertIn("127.0.0.1:8080:8080", compose_text)
        self.assertIn("etovucca", compose_text)

        dockerfile_text = dockerfile.read_text(encoding="utf-8")
        self.assertIn("EXPOSE 8080", dockerfile_text)
        self.assertIn("make -C /opt/etovucca/app/src", dockerfile_text)


if __name__ == "__main__":
    unittest.main()
