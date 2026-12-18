"""The C-- Handbook and product pages: every example runs and prints exactly what
the page shows, every 'mistake' really fails, and every internal link resolves."""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web"))

import handbook_content as hc  # noqa: E402
import handbook_render as hr  # noqa: E402
import product_pages as pp  # noqa: E402
import seo  # noqa: E402
from cmm.analyzer import analyze  # noqa: E402
from cmm.errors import CmmError  # noqa: E402
from cmm.interpreter import Interpreter  # noqa: E402
from cmm.lexer import normalize_source, tokenize  # noqa: E402
from cmm.parser import parse  # noqa: E402


def run(source: str, stdin: str = "") -> tuple[str, str | None]:
    out = io.StringIO()
    try:
        prog = parse(tokenize(normalize_source(source)))
        errors = analyze(prog)
        if errors:
            return out.getvalue(), errors[0].code
        Interpreter(out=out, max_steps=5_000_000, stdin=io.StringIO(stdin)).run_program(prog)
    except CmmError as e:
        return out.getvalue(), e.code
    return out.getvalue(), None


def _all_blocks():
    for c in hc.chapters():
        for i, b in enumerate(c.blocks):
            yield f"{c.slug}#{i}:{b.file}", b
    for slug in ("install", "changelog"):
        for i, b in enumerate(pp.markdown_page(slug)[2]):
            yield f"pages/{slug}#{i}:{b.file}", b


EXAMPLES = [pytest.param(b, id=name) for name, b in _all_blocks() if b.kind == "code"]
MISTAKES = [pytest.param(b, id=name) for name, b in _all_blocks() if b.kind == "diag"]


def test_handbook_has_its_chapters_in_order():
    chapters = hc.chapters()
    assert len(chapters) >= 12
    assert [c.number for c in chapters] == list(range(1, len(chapters) + 1))
    assert chapters[0].slug == "welcome" and chapters[-1].slug == "quick-reference"
    assert len({c.slug for c in chapters}) == len(chapters)


@pytest.mark.parametrize("block", EXAMPLES)
def test_example_prints_what_the_page_shows(block):
    out, err = run(block.text, block.stdin)
    assert err is None, f"example failed with {err}"
    assert out == block.output


@pytest.mark.parametrize("block", MISTAKES)
def test_mistake_example_really_fails(block):
    _, err = run(block.text)
    assert err is not None, "a mistake example must produce a diagnostic"


def _internal_links(html: str):
    return {h.split("#")[0] for h in re.findall(r'href="(/[^"]*)"', html) if not h.startswith("//")}


def test_every_internal_link_resolves():
    known = {p.path for p in seo.PAGES} | {"/learn"}
    html = hr.render_index() + "".join(hr.render_chapter(c) for c in hc.chapters())
    html += pp.render_markdown_page("install", "install") + pp.render_markdown_page("changelog", "changelog")
    html += pp.render_examples()
    for link in _internal_links(html):
        path = link.split("?")[0]
        if path.startswith("/document/"):
            assert (ROOT / path.lstrip("/")).is_file(), link
        elif path.startswith("/learn/"):
            continue  # lesson links are checked by the course tests
        else:
            assert path in known, f"broken internal link {link}"


def test_handbook_pdf_is_present_and_linked():
    pdf = ROOT / seo.HANDBOOK_PDF_PATH.lstrip("/")
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"
    assert seo.HANDBOOK_PDF_PATH in hr.render_index()


def test_print_document_has_every_chapter_and_no_controls():
    doc = hr.render_print_document("", "")
    for c in hc.chapters():
        assert f'id="ch-{c.slug}"' in doc
    assert 'data-action="run"' not in doc and "lx-source" not in doc


def test_examples_gallery_opens_each_example_in_the_playground():
    html = pp.render_examples()
    for key in pp.SAMPLE_PRESETS:
        assert f'href="/playground?example={key}"' in html
        assert key in pp.EXAMPLE_COPY, f"add plain-language copy for example {key!r}"


def test_no_school_project_framing_anywhere_on_the_site():
    pages = [seo.render_page(p) for p in seo.PAGES]
    banned = re.compile(r"\bSCOPE\b|24B[A-Z]{2}\d|(?i:capstone|hariharan|faculty|advisor|compiler design project)")
    for page, html in zip(seo.PAGES, pages):
        assert not banned.search(html), f"{page.path}: {banned.search(html).group(0)}"
    for text in (seo.llms_txt(), seo.humans_txt()):
        assert not banned.search(text)


HOME_PROGRAMS = {
    "bounds": "module m;\n\nfn main() {\n    let scores = [90, 85, 70];\n    print(scores[3]);\n}\n",
    "overflow": "module m;\n\nfn main() {\n    mut big = 9223372036854775807;\n    big = big + 1;\n}\n",
}


@pytest.mark.parametrize("key", sorted(HOME_PROGRAMS))
def test_home_page_shows_the_real_compiler_message(key):
    """The home page quotes C-- error messages; they must be exactly what C-- prints."""
    import course_render as cr
    home = (ROOT / "web" / "content" / "home.html").read_text(encoding="utf-8")
    shown = re.search(rf'<code data-home-diag="{key}">(.*?)</code>', home).group(1)
    stage, text = cr.diagnostic_for(HOME_PROGRAMS[key], "home.cmm")
    first_line = text.splitlines()[0]
    assert first_line.split(": ", 1)[1] == shown


def test_handbook_pdf_was_built_from_the_current_chapters():
    """The PDF is committed (Cloudflare's build has no Chrome), so it must be rebuilt after editing a chapter."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_handbook_pdf as b
    stamp = b.STAMP.read_text(encoding="utf-8").strip() if b.STAMP.is_file() else ""
    assert stamp == b.source_hash(), "chapters changed: run python3 scripts/build_handbook_pdf.py and commit the PDF"
