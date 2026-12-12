"""Entry point for the in-browser compiler (web/py/worker.js).

Mirrors the POST routes of web/server.py so the page cannot tell the difference.
"""

from __future__ import annotations

import json

from compiler_service import CompilerService


def handle(endpoint: str, body_json: str):
    try:
        payload = json.loads(body_json)
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
    except ValueError:
        return 400, json.dumps({"success": False, "error": "Invalid JSON payload"})
    code = payload.get("code", "")
    if not isinstance(code, str):
        code = str(code)
    help_enabled = payload.get("help_enabled", True)

    if endpoint == "/api/run":
        stdin = payload.get("stdin", "")
        result = CompilerService.run_code(code, help_enabled=help_enabled, stdin=stdin if isinstance(stdin, str) else "")
    elif endpoint == "/api/grade":
        fields = [payload.get(k, "") for k in ("track", "lesson", "exercise")]
        if not all(isinstance(f, str) and f for f in fields):
            return 400, json.dumps({"success": False, "error": "track, lesson and exercise are required"})
        result = CompilerService.grade(*fields, code)
    elif endpoint == "/api/check":
        result = CompilerService.check_code(code, help_enabled=help_enabled)
    elif endpoint == "/api/transpile":
        result = CompilerService.transpile_code(code, help_enabled=help_enabled)
    elif endpoint == "/api/ast":
        result = CompilerService.inspect_ast(code)
    elif endpoint == "/api/tokens":
        result = CompilerService.inspect_tokens(code)
    else:
        return 404, json.dumps({"error": "Endpoint not found"})
    return 200, json.dumps(result)
