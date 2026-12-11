"""Cloudflare Python Worker serving the C-- compiler API (/api/*).

Same routes and JSON as web/server.py; the compiler itself is the shared
compiler_service module, copied here with the cmm package by cloudflare/build.py.
"""
import json
from urllib.parse import urlsplit

from workers import Response, WorkerEntrypoint

from compiler_service import SAMPLE_PRESETS, CompilerService

MAX_BODY = 1_000_000
BASE_HEADERS = {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "X-Content-Type-Options": "nosniff",
}
POST_ROUTES = {
    "/api/run": lambda code, h: CompilerService.run_code(code, help_enabled=h),
    "/api/check": lambda code, h: CompilerService.check_code(code, help_enabled=h),
    "/api/transpile": lambda code, h: CompilerService.transpile_code(code, help_enabled=h),
    "/api/ast": lambda code, _h: CompilerService.inspect_ast(code),
    "/api/tokens": lambda code, _h: CompilerService.inspect_tokens(code),
}


def _json(data, status=200):
    return Response(json.dumps(data), status=status, headers=BASE_HEADERS)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlsplit(request.url).path
        method = request.method.upper()

        if method == "OPTIONS":
            return Response("", status=204, headers=BASE_HEADERS)
        if path in ("/", "/api", "/api/health"):
            return _json({"service": "cmm-api", "status": "ok"})
        if path == "/api/presets":
            if method not in ("GET", "HEAD"):
                return _json({"error": "Method not allowed"}, 405)
            return _json(SAMPLE_PRESETS)

        handler = POST_ROUTES.get(path)
        if handler is None:
            return _json({"error": "Endpoint not found"}, 404)
        if method != "POST":
            return _json({"error": "Method not allowed"}, 405)

        body = await request.text()
        if len(body.encode("utf-8")) > MAX_BODY:
            return _json({"success": False, "error": "Payload too large"}, 413)
        try:
            payload = json.loads(body or "{}")
            if not isinstance(payload, dict):
                raise ValueError("payload must be an object")
        except Exception:
            return _json({"success": False, "error": "Invalid JSON payload"}, 400)

        code = payload.get("code", "")
        if not isinstance(code, str):
            code = str(code)
        return _json(handler(code, payload.get("help_enabled", True)))
