"""The in-browser compiler (Cloudflare build) answers exactly like the Python server."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "web" / "py"))

import browser_api  # noqa: E402
from compiler_service import CompilerService  # noqa: E402

PROGRAM = 'module m;\nfn main() {\n    let s = input();\n    print(s + "!");\n}\n'


def _load_build():
    spec = importlib.util.spec_from_file_location("build_static", REPO / "scripts" / "build_static.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call(endpoint, payload):
    status, body = browser_api.handle(endpoint, json.dumps(payload))
    return status, json.loads(body)


def test_routes_match_the_server():
    assert call("/api/run", {"code": PROGRAM, "stdin": "hi\n"}) == (200, CompilerService.run_code(PROGRAM, stdin="hi\n"))
    for endpoint, method in (("/api/check", CompilerService.check_code), ("/api/transpile", CompilerService.transpile_code)):
        assert call(endpoint, {"code": PROGRAM}) == (200, method(PROGRAM, help_enabled=True))
    assert call("/api/ast", {"code": PROGRAM})[1]["success"] is True
    assert call("/api/tokens", {"code": PROGRAM})[1]["success"] is True
    assert call("/api/nope", {"code": PROGRAM})[0] == 404
    assert browser_api.handle("/api/run", "[1]")[0] == 400


def test_grade_matches_the_server():
    import course_content as cc
    ex = cc.find_exercise("foundations", "first-program", "greeting")
    payload = {"track": "foundations", "lesson": "first-program", "exercise": "greeting", "code": ex.solution}
    status, data = call("/api/grade", payload)
    assert status == 200 and data["verdict"] == "accepted"
    assert call("/api/grade", {"code": ex.solution})[0] == 400


def test_bundle_is_self_contained(tmp_path):
    """The zip the browser unpacks must run on its own, with no repository on the path."""
    build = _load_build()
    with zipfile.ZipFile(__import__("io").BytesIO(build.compiler_bundle())) as zf:
        names = set(zf.namelist())
        assert {"browser_api.py", "compiler_service.py", "course_content.py", "cmm/interpreter.py"} <= names
        zf.extractall(tmp_path)
    # As in web/py/worker.js: only the unpacked bundle is on the path
    script = (f"import sys; sys.path.insert(0, {str(tmp_path)!r}); import json, browser_api; "
              f"print(browser_api.handle('/api/run', json.dumps({{'code': {PROGRAM!r}, 'stdin': 'ok'}}))[1])")
    result = subprocess.run([sys.executable, "-I", "-c", script], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["output"] == "ok!\n"
