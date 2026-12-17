#!/usr/bin/env python3
"""Build the site as static files for Cloudflare (Workers static assets).

Every page is pre-rendered from the same templates the Python server uses, and
the compiler runs in the visitor's browser through Pyodide (Python compiled to
WebAssembly), so the deployed site needs no server code at all.

    SITE_URL=https://example.workers.dev python3 scripts/build_static.py
    npx wrangler deploy

Output goes to dist/ (git-ignored). Pyodide is downloaded once from the npm
registry into .cache/, checked against a pinned SHA-512, and hosted with the site.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WEB = REPO / "web"
DIST = REPO / "dist"
CACHE = REPO / ".cache"

PYODIDE_VERSION = "314.0.8"
PYODIDE_TARBALL = f"https://registry.npmjs.org/pyodide/-/pyodide-{PYODIDE_VERSION}.tgz"
PYODIDE_SHA512 = "74Wq1kXOC+CCEzAfxuRAO701nAcCMLjf8NrwvWpu8S41dVMXwXmLQ05dYB+F4e46AdnGo0oq7YHSVUpHsoarLQ=="
PYODIDE_FILES = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(WEB))

import seo  # noqa: E402  (reads SITE_URL from the environment)
import course_content as cc  # noqa: E402
import course_render  # noqa: E402
from compiler_service import SAMPLE_PRESETS  # noqa: E402


def short_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:10]


def write(rel: str, data) -> Path:
    path = DIST / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(data, encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Pyodide and the compiler bundle
# ---------------------------------------------------------------------------

def pyodide_package() -> Path:
    """Unpacked Pyodide npm package, downloaded and verified on first use."""
    target = CACHE / f"pyodide-{PYODIDE_VERSION}"
    if all((target / name).exists() for name in PYODIDE_FILES):
        return target
    print(f"Downloading Pyodide {PYODIDE_VERSION} from the npm registry ...")
    with urllib.request.urlopen(PYODIDE_TARBALL, timeout=120) as res:
        blob = res.read()
    digest = base64.b64encode(hashlib.sha512(blob).digest()).decode()
    if digest != PYODIDE_SHA512:
        sys.exit(f"Pyodide tarball checksum mismatch: got sha512-{digest}")
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for name in PYODIDE_FILES:
            member = tar.getmember(f"package/{name}")
            (target / name).write_bytes(tar.extractfile(member).read())
    return target


def compiler_bundle() -> bytes:
    """The compiler and course as a zip that the worker unpacks into Pyodide."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted((REPO / "cmm").rglob("*.py")):
            if "__pycache__" not in path.parts:
                zf.write(path, path.relative_to(REPO).as_posix())
        for name in ("compiler_service.py", "course_content.py"):
            zf.write(WEB / name, name)
        zf.write(WEB / "py" / "browser_api.py", "browser_api.py")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_file(path: str) -> str:
    return "index.html" if path == "/" else path.strip("/") + ".html"


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()

    # Compiler: Pyodide under a versioned path, the bundle and worker named by content hash
    pkg = pyodide_package()
    py_base = f"/pyodide/{PYODIDE_VERSION}/"
    (DIST / py_base.strip("/")).mkdir(parents=True)
    for name in PYODIDE_FILES:
        shutil.copy2(pkg / name, DIST / py_base.strip("/") / name)
    bundle = compiler_bundle()
    bundle_name = f"cmm-bundle-{short_hash(bundle)}.zip"
    write(f"py/{bundle_name}", bundle)
    worker = (WEB / "py" / "worker.js").read_text(encoding="utf-8")
    worker = worker.replace('"/pyodide/pyodide.mjs"', json.dumps(py_base + "pyodide.mjs"))
    worker = worker.replace('indexURL: "/pyodide/"', f"indexURL: {json.dumps(py_base)}")
    worker = worker.replace('"./cmm-bundle.zip"', json.dumps("./" + bundle_name))
    assert py_base in worker and bundle_name in worker, "worker.js placeholders changed"
    write("py/worker.js", worker)
    worker_url = f"/py/worker.js?v={short_hash(worker.encode())}"
    runtime_meta = f'<meta name="cmm-runtime" content="browser" data-worker="{worker_url}">'

    pages = [(p, page_file(p.path), None, True) for p in seo.PAGES]
    pages.append((seo.LEARN_PAGE, "learn.html", course_render.render_hub(), True))
    for track, unit_index, unit, lesson in cc.all_lessons():
        pages.append((seo.lesson_page(track, lesson), f"learn/{track.slug}/{lesson.slug}.html",
                      course_render.render_lesson(track, unit_index, unit, lesson), True))
    pages.append((seo.NOT_FOUND, "404.html", None, False))

    script_hashes = set()
    for page, rel, section, indexable in pages:
        doc = seo.render_page(page, indexable=indexable, section_html=section)
        doc = doc.replace("<head>", "<head>\n    " + runtime_meta, 1)
        script_hashes.add(tuple(seo.inline_script_hashes(doc)))
        write(rel, doc)
    if len(script_hashes) != 1:
        sys.exit("Pages carry different inline scripts; one site-wide CSP would block some of them.")

    # Static files
    for name in ("style.css", "runtime.js", "app.js", "learn.js"):
        shutil.copy2(WEB / name, DIST / name)
    for font in (WEB / "fonts").glob("*.woff2"):
        write(f"fonts/{font.name}", font.read_bytes())
    for asset in (REPO / "assets").iterdir():
        if asset.suffix.lower() in (".png", ".ico", ".svg"):
            write(f"assets/{asset.name}", asset.read_bytes())
    shutil.copy2(REPO / "assets" / "cmm.ico", DIST / "favicon.ico")
    for doc in (REPO / "document").glob("*.pdf"):
        write(f"document/{doc.name}", doc.read_bytes())

    write("robots.txt", seo.robots_txt())
    write("sitemap.xml", seo.sitemap_xml(REPO))
    write("site.webmanifest", seo.web_manifest())
    write("llms.txt", seo.llms_txt())
    write("llms-full.txt", seo.llms_full_txt())
    write("humans.txt", seo.humans_txt())
    write(f"{seo.INDEXNOW_KEY}.txt", seo.INDEXNOW_KEY)
    write("api/presets.json", json.dumps(SAMPLE_PRESETS))

    # Headers: the server's security policy, plus WebAssembly and a worker for the compiler
    # Cloudflare Web Analytics is switched on for the site's domain, so Cloudflare
    # injects its beacon script; allow exactly that script and its report endpoint.
    beacon = "https://static.cloudflareinsights.com"
    scripts = " ".join(["'self'", "'wasm-unsafe-eval'"] + list(next(iter(script_hashes))) + [beacon])
    csp = (f"default-src 'self'; script-src {scripts}; worker-src 'self'; style-src 'self'; "
           "img-src 'self' data:; font-src 'self'; connect-src 'self' https://cloudflareinsights.com; manifest-src 'self'; "
           "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'self'")
    write("_headers", "\n".join([
        "/*",
        "  X-Content-Type-Options: nosniff",
        "  Referrer-Policy: strict-origin-when-cross-origin",
        "  X-Frame-Options: SAMEORIGIN",
        f"  Content-Security-Policy: {csp}",
        f"{py_base}*",
        "  Cache-Control: public, max-age=31536000, immutable",
        "/py/cmm-bundle-*",
        "  Cache-Control: public, max-age=31536000, immutable",
        "/fonts/*",
        "  Cache-Control: public, max-age=31536000, immutable",
        "/site.webmanifest",
        "  Content-Type: application/manifest+json; charset=utf-8",
        "",
    ]))
    # Track URLs open the course map at that track, as on the Python server
    write("_redirects", "".join(f"/learn/{t.slug} /learn#{t.slug} 301\n" for t in cc.TRACKS))

    files = [p for p in DIST.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    print(f"Built {len(pages)} pages, {len(files)} files, {size / 1e6:.1f} MB into {DIST.relative_to(REPO)}/"
          f" for {seo.SITE_URL}")


if __name__ == "__main__":
    main()
