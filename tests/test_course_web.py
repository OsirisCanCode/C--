"""The course as the web server serves it: routes, page markup, structured data and the grader."""

from __future__ import annotations

import importlib.util
import json
import re
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def _load_server():
    spec = importlib.util.spec_from_file_location("cmm_web_server_course", WEB_DIR / "server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


server_module = _load_server()
cc = server_module.course_content
render = server_module.course_render


@pytest.fixture(scope="module")
def base_url():
    httpd = server_module.StudioServer(("127.0.0.1", 0), server_module.CmmRequestHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, data=None, headers=None):
    request = urllib.request.Request(url, data=data, headers=headers or {})
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=20) as res:
            return res.status, res.headers, res.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        return err.code, err.headers, err.read().decode("utf-8")


def post(base_url, path, payload):
    status, _, body = fetch(base_url + path, data=json.dumps(payload).encode(),
                            headers={"Content-Type": "application/json"})
    return status, json.loads(body)


ALL_LESSONS = [(t.slug, l.slug) for t, _, _, l in cc.all_lessons()]


# ---------------------------------------------------------------------------
# Routes and pages
# ---------------------------------------------------------------------------

def test_hub_lists_every_lesson(base_url):
    status, headers, body = fetch(base_url + "/learn")
    assert status == 200 and headers["Content-Type"].startswith("text/html")
    assert body.count("<h1") == 1
    for track, lesson in ALL_LESSONS:
        assert f'href="/learn/{track}/{lesson}"' in body
    assert 'class="tab-view active learn-view"' in body
    assert "/learn.js?v=" in body
    assert 'class="nav-tab active" href="/learn"' in body or re.search(r'class="nav-tab active"[^>]*data-tab="learn"', body)


@pytest.mark.parametrize("track,lesson", ALL_LESSONS)
def test_every_lesson_page_renders(base_url, track, lesson):
    status, _, body = fetch(f"{base_url}/learn/{track}/{lesson}")
    assert status == 200
    assert body.count("<h1") == 1
    assert 'id="workbench"' in body and 'id="wb-submit"' in body
    assert '"@type": "LearningResource"' in body or '"@type":"LearningResource"' in body
    # Inline style attributes are blocked by the page's CSP
    assert not re.search(r'<[^>]+\sstyle="', body)


def test_course_redirects_and_404s(base_url):
    status, headers, _ = fetch(base_url + "/learn/foundations")
    assert status == 301 and headers["Location"].endswith("/learn#foundations")
    status, headers, _ = fetch(base_url + "/learn/foundations/first-program/")
    assert status == 301 and headers["Location"].endswith("/learn/foundations/first-program")
    assert fetch(base_url + "/learn/foundations/no-such-lesson")[0] == 404
    assert fetch(base_url + "/learn/nowhere/first-program")[0] == 404
    assert fetch(base_url + "/learn/../server.py")[0] in (301, 404)


def test_sitemap_lists_the_course(base_url):
    body = fetch(base_url + "/sitemap.xml")[2]
    assert "/learn</loc>" in body
    for track, lesson in ALL_LESSONS:
        assert f"/learn/{track}/{lesson}</loc>" in body


def test_learn_script_is_served(base_url):
    status, headers, body = fetch(base_url + "/learn.js")
    assert status == 200 and "javascript" in headers["Content-Type"]
    assert "cmm-learn" in body


# ---------------------------------------------------------------------------
# Server-side rendering details
# ---------------------------------------------------------------------------

def test_mistake_blocks_show_the_real_diagnostic():
    for _, _, _, lesson in cc.all_lessons():
        for block in lesson.blocks:
            if block.kind == "diag":
                stage, text = render.diagnostic_for(block.text, block.file)
                assert stage in ("Doesn't compile", "Stops while running")
                assert "error" in text


def test_callouts_pair_code_with_text():
    """Every numbered callout in an example is explained in the text that follows it."""
    for _, _, _, lesson in cc.all_lessons():
        blocks = lesson.blocks
        for i, block in enumerate(blocks):
            if block.kind != "code":
                continue
            numbers = render.CALLOUT_RE.findall(block.text)
            if not numbers:
                continue
            following = " ".join(b.text for b in blocks[i + 1:i + 3] if b.kind in ("p", "note"))
            for n in numbers:
                assert f"[[{n}]]" in following, (lesson.slug, n)
            # The program a learner runs or copies never contains the markers
            assert "[[" not in render.strip_callouts(block.text)


def test_highlighter_escapes_html():
    out = render.highlight('print("<b>&");')
    assert "<b>" not in out and "&lt;b&gt;&amp;" in out


# ---------------------------------------------------------------------------
# The grader
# ---------------------------------------------------------------------------

def test_grade_accepts_every_reference_solution(base_url):
    for track, _, _, lesson in cc.all_lessons():
        for ex in lesson.exercises:
            status, data = post(base_url, "/api/grade",
                                {"track": track.slug, "lesson": lesson.slug, "exercise": ex.id, "code": ex.solution})
            assert status == 200 and data["verdict"] == "accepted", (lesson.slug, ex.id, data)
            assert data["passed"] == data["total"] == len(ex.tests)


def test_grade_verdicts(base_url):
    target = {"track": "foundations", "lesson": "first-program", "exercise": "greeting"}
    _, data = post(base_url, "/api/grade", {**target, "code": "module m;\nfn main() {\n    print(1)\n}\n"})
    assert data["verdict"] == "compile_error" and "solution.cmm:" in data["diagnostic"]

    _, data = post(base_url, "/api/grade", {**target, "code": 'module m;\nfn main() {\n    print("nope");\n}\n'})
    assert data["verdict"] == "wrong_answer" and data["tests"][0]["output"] == "nope\n"

    _, data = post(base_url, "/api/grade", {**target, "code": "module m;\nfn main() {\n    let xs = [1];\n    print(xs[3]);\n}\n"})
    assert data["verdict"] == "runtime_error" and data["tests"][0]["code"].startswith("R")

    _, data = post(base_url, "/api/grade", {**target, "code": "module m;\nfn main() {\n    while (true) {\n    }\n}\n"})
    assert data["verdict"] == "step_limit"


def test_grade_rejects_bad_requests(base_url):
    status, data = post(base_url, "/api/grade", {"code": "module m; fn main() {}"})
    assert status == 400 and data["success"] is False
    status, data = post(base_url, "/api/grade", {"track": "x", "lesson": "y", "exercise": "z", "code": ""})
    assert data["success"] is False


def test_run_accepts_stdin(base_url):
    code = "module m;\nfn main() {\n    let s = input();\n    print(s + \"!\");\n}\n"
    status, data = post(base_url, "/api/run", {"code": code, "stdin": "hi\n"})
    assert status == 200 and data["success"] is True and data["output"] == "hi!\n"
