#!/usr/bin/env python3
"""
C-- Interactive Web Playground & Documentation Server.
Zero-dependency backend powered by Python's standard http.server.
Directly communicates with the C-- compiler, interpreter, and C99 transpiler.
"""

from __future__ import annotations
import email.utils
import gzip
import hashlib
import http.server
import json
import mimetypes
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, Optional
from urllib.parse import urlsplit

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import seo
import course_content
import course_render

WEB_DIR = Path(__file__).resolve().parent
DEFAULT_PORT = 8000
from compiler_service import CompilerService, SAMPLE_PRESETS, GRADE_MAX_STEPS, GRADE_MAX_OUTPUT  # noqa: E402


# Files under web/ that may be served directly (templates, content and Python sources are private)
STATIC_EXTENSIONS = {".css", ".js", ".woff2", ".png", ".svg", ".ico", ".txt", ".json"}
COMPRESSIBLE_TYPES = ("text/", "application/javascript", "application/json", "application/xml",
                      "image/svg+xml", "application/manifest+json")
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".xml": "application/xml; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".icns": "image/icns",
    ".pdf": "application/pdf",
    ".woff2": "font/woff2",
}
LEGACY_REDIRECTS = {"/index.html": "/"}
CACHE_HTML = "public, max-age=60, must-revalidate"
CACHE_STATIC = "public, max-age=86400"
CACHE_IMMUTABLE = "public, max-age=31536000, immutable"


def content_type_for(path: Path) -> str:
    return CONTENT_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"


def safe_join(base: Path, subpath: str) -> Optional[Path]:
    """Resolve subpath under base, refusing anything that escapes it (path traversal)."""
    try:
        candidate = (base / subpath).resolve()
        base_resolved = base.resolve()
    except (OSError, ValueError):
        return None
    if candidate != base_resolved and base_resolved not in candidate.parents:
        return None
    return candidate if candidate.is_file() else None


class CmmRequestHandler(http.server.BaseHTTPRequestHandler):
    """Serves rendered pages, static assets, crawl files, and the C-- REST API."""

    server_version = "CmmStudio/0.2"
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------------ API
    def do_POST(self):
        path = urlsplit(self.path).path
        try:
            content_length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            content_length = 0
        if content_length > 1_000_000:
            self._send_json({"success": False, "error": "Payload too large"}, status=413)
            return
        post_data = self.rfile.read(content_length) if content_length > 0 else b"{}"

        try:
            payload = json.loads(post_data.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("payload must be an object")
        except Exception:
            self._send_json({"success": False, "error": "Invalid JSON payload"}, status=400)
            return

        code = payload.get("code", "")
        if not isinstance(code, str):
            code = str(code)
        help_enabled = payload.get("help_enabled", True)

        if path == "/api/run":
            stdin = payload.get("stdin", "")
            res = CompilerService.run_code(code, help_enabled=help_enabled, stdin=stdin if isinstance(stdin, str) else "")
            self._send_json(res)
        elif path == "/api/grade":
            fields = [payload.get(k, "") for k in ("track", "lesson", "exercise")]
            if not all(isinstance(f, str) and f for f in fields):
                self._send_json({"success": False, "error": "track, lesson and exercise are required"}, status=400)
                return
            self._send_json(CompilerService.grade(*fields, code))
        elif path == "/api/check":
            res = CompilerService.check_code(code, help_enabled=help_enabled)
            self._send_json(res)
        elif path == "/api/transpile":
            res = CompilerService.transpile_code(code, help_enabled=help_enabled)
            self._send_json(res)
        elif path == "/api/ast":
            res = CompilerService.inspect_ast(code)
            self._send_json(res)
        elif path == "/api/tokens":
            res = CompilerService.inspect_tokens(code)
            self._send_json(res)
        else:
            self._send_json({"error": "Endpoint not found"}, status=404)

    # ------------------------------------------------------------ GET/HEAD
    def do_GET(self):
        self._dispatch(send_body=True)

    def do_HEAD(self):
        self._dispatch(send_body=False)

    def _dispatch(self, send_body: bool):
        parts = urlsplit(self.path)
        path = parts.path or "/"

        if path == "/api/presets":
            self._send_json(SAMPLE_PRESETS, send_body=send_body)
            return
        if path.startswith("/api/"):
            self._send_json({"error": "Endpoint not found"}, status=404, send_body=send_body)
            return

        # Canonical URL forms: /index.html -> /, /reference/ -> /reference
        target = LEGACY_REDIRECTS.get(path)
        if target is None and len(path) > 1 and path.endswith("/") and path.rstrip("/") in seo.PAGES_BY_PATH:
            target = path.rstrip("/")
        if target is not None:
            self._redirect(target + (f"?{parts.query}" if parts.query else ""))
            return

        page = seo.PAGES_BY_PATH.get(path)
        if page is not None:
            self._send_page(page, status=200, send_body=send_body)
            return

        if path == "/learn" or path.startswith("/learn/"):
            self._send_course(path, parts.query, send_body)
            return

        text_routes = {
            "/robots.txt": (seo.robots_txt, ".txt"),
            "/sitemap.xml": (lambda: seo.sitemap_xml(REPO_ROOT), ".xml"),
            "/site.webmanifest": (seo.web_manifest, ".webmanifest"),
            "/llms.txt": (seo.llms_txt, ".txt"),
            "/llms-full.txt": (seo.llms_full_txt, ".txt"),
            "/humans.txt": (seo.humans_txt, ".txt"),
        }
        if path in text_routes:
            producer, ext = text_routes[path]
            self._send_bytes(producer().encode("utf-8"), CONTENT_TYPES[ext], CACHE_HTML, send_body=send_body)
            return

        indexnow = seo.indexnow_key_file(path)
        if indexnow is not None:
            self._send_bytes(indexnow.encode("utf-8"), CONTENT_TYPES[".txt"], CACHE_HTML, send_body=send_body)
            return

        verification = seo.google_verification_file(path)
        if verification is not None:
            self._send_bytes(verification.encode("utf-8"), CONTENT_TYPES[".html"], CACHE_HTML, send_body=send_body)
            return

        if path == "/favicon.ico":
            self._send_file(REPO_ROOT / "assets" / "cmm.ico", query=parts.query, send_body=send_body)
            return

        for prefix, folder in (("/assets/", "assets"), ("/document/", "document"), ("/docs/", "docs")):
            if path.startswith(prefix):
                file_path = safe_join(REPO_ROOT / folder, path[len(prefix):])
                if file_path is not None:
                    self._send_file(file_path, query=parts.query, send_body=send_body)
                    return
                break

        file_path = safe_join(seo.WEB_DIR, path.lstrip("/"))
        if file_path is not None and file_path.suffix.lower() in STATIC_EXTENSIONS \
                and file_path.parent.name not in ("templates", "content", "__pycache__"):
            self._send_file(file_path, query=parts.query, send_body=send_body)
            return

        self._send_page(seo.NOT_FOUND, status=404, send_body=send_body, indexable=False)

    # ------------------------------------------------------------- helpers
    def _security_headers(self, csp: Optional[str] = None):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        if csp:
            self.send_header("Content-Security-Policy", csp)

    def _page_csp(self, document: str) -> str:
        scripts = " ".join(["'self'"] + seo.inline_script_hashes(document))
        return (
            "default-src 'self'; "
            f"script-src {scripts}; "
            "style-src 'self'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "manifest-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'self'"
        )

    def _send_page(self, page, status: int, send_body: bool, indexable: bool = True,
                   section_html: Optional[str] = None):
        document = seo.render_page(page, indexable=indexable, section_html=section_html)
        self._send_bytes(document.encode("utf-8"), CONTENT_TYPES[".html"], CACHE_HTML, status=status,
                         send_body=send_body, csp=self._page_csp(document))

    def _send_course(self, path: str, query: str, send_body: bool):
        if path != "/learn" and path.endswith("/"):
            self._redirect(path.rstrip("/") + (f"?{query}" if query else ""))
            return
        if path == "/learn":
            self._send_page(seo.LEARN_PAGE, status=200, send_body=send_body, section_html=course_render.render_hub())
            return
        m = re.fullmatch(r"/learn/([a-z0-9-]+)(?:/([a-z0-9-]+))?", path)
        if m and m.group(2) is None and m.group(1) in course_content.TRACKS_BY_SLUG:
            self._redirect(f"/learn#{m.group(1)}")
            return
        found = course_content.find_lesson(m.group(1), m.group(2)) if m and m.group(2) else None
        if found is None:
            self._send_page(seo.NOT_FOUND, status=404, send_body=send_body, indexable=False)
            return
        track, unit_index, unit, lesson = found
        self._send_page(seo.lesson_page(track, lesson), status=200, send_body=send_body,
                        section_html=course_render.render_lesson(track, unit_index, unit, lesson))

    def _send_file(self, file_path: Path, query: str, send_body: bool):
        ctype = content_type_for(file_path)
        cache = CACHE_IMMUTABLE if "v=" in query else CACHE_STATIC
        extra = {}
        if file_path.suffix.lower() == ".pdf":
            extra["X-Robots-Tag"] = "index, follow"
        stat = file_path.stat()
        extra["Last-Modified"] = email.utils.formatdate(stat.st_mtime, usegmt=True)
        try:
            body = file_path.read_bytes()
        except OSError:
            self._send_page(seo.NOT_FOUND, status=404, send_body=send_body, indexable=False)
            return
        self._send_bytes(body, ctype, cache, send_body=send_body, extra=extra)

    def _accepts_gzip(self) -> bool:
        return "gzip" in self.headers.get("Accept-Encoding", "").lower()

    def _send_bytes(self, body: bytes, ctype: str, cache: str, status: int = 200, send_body: bool = True,
                    csp: Optional[str] = None, extra: Optional[Dict[str, str]] = None):
        etag = '"' + hashlib.sha256(body).hexdigest()[:20] + '"'
        if status == 200 and etag in self.headers.get("If-None-Match", ""):
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        encoded = body
        compress = len(body) > 512 and ctype.startswith(COMPRESSIBLE_TYPES) and self._accepts_gzip()
        if compress:
            encoded = gzip.compress(body, compresslevel=6)

        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", cache)
        self.send_header("ETag", etag)
        if ctype.startswith(COMPRESSIBLE_TYPES):
            self.send_header("Vary", "Accept-Encoding")
        if compress:
            self.send_header("Content-Encoding", "gzip")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self._security_headers(csp)
        self.end_headers()
        if send_body:
            self._write(encoded)

    def _redirect(self, location: str):
        self.send_response(301)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()

    def _send_json(self, data: Dict[str, Any], status: int = 200, send_body: bool = True):
        body = json.dumps(data).encode("utf-8")
        if len(body) > 1024 and self._accepts_gzip():
            body_out, encoding = gzip.compress(body, compresslevel=6), "gzip"
        else:
            body_out, encoding = body, None
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body_out)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Vary", "Accept-Encoding")
        if encoding:
            self.send_header("Content-Encoding", encoding)
        self.send_header("Access-Control-Allow-Origin", "*")
        self._security_headers()
        self.end_headers()
        if send_body:
            self._write(body_out)

    def _write(self, data: bytes):
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass


class StudioServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def run_server(port: int = DEFAULT_PORT):
    ports_to_try = [port] if port != DEFAULT_PORT else [port, 8080, 8081, 8888, 5000]
    for p in ports_to_try:
        try:
            with StudioServer(("", p), CmmRequestHandler) as httpd:
                print(f"C-- Web Playground & Documentation Server running on port {p}")
                print(f"URL: http://localhost:{p}")
                print("Press Ctrl+C to terminate.")
                httpd.serve_forever()
                return
        except OSError as e:
            if port != DEFAULT_PORT:
                print(f"Error: Port {p} is unavailable: {e}")
                sys.exit(1)
            print(f"Port {p} in use, trying next port...")


if __name__ == "__main__":
    env_port = os.environ.get("PORT")
    if env_port and env_port.isdigit():
        port_arg = int(env_port)
    elif len(sys.argv) > 1 and sys.argv[1].isdigit():
        port_arg = int(sys.argv[1])
    else:
        port_arg = DEFAULT_PORT
    run_server(port_arg)
