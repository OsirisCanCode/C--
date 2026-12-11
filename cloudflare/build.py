#!/usr/bin/env python3
"""Build the C-- web studio for Cloudflare.

    python3 cloudflare/build.py [--site-url https://<project>.pages.dev]

Writes two deployable trees:

* cloudflare/pages/dist/  - the static frontend for Cloudflare Pages: every page
  pre-rendered by web/seo.py (same HTML the Python server sends), the crawl
  files, CSS/JS/fonts/assets, plus _headers (CSP, caching) and _redirects.
* cloudflare/api/src/     - the Python Worker that serves /api/*: entry.py plus
  copies of the cmm package and web/compiler_service.py.

Pages forwards /api/* to the Worker through a service binding
(cloudflare/pages/functions/api/[[path]].js), so the browser only ever talks
to one origin and the site's `connect-src 'self'` policy still holds.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WEB = REPO / "web"
DIST = HERE / "pages" / "dist"
API_SRC = HERE / "api" / "src"
DEFAULT_SITE_URL = "https://cmm-studio.pages.dev"

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "SAMEORIGIN",
}
IMMUTABLE = "public, max-age=31536000, immutable"   # URLs carry ?v=<content hash>
STATIC = "public, max-age=86400"
HTML = "public, max-age=60, must-revalidate"


def csp(script_hashes: list[str]) -> str:
    scripts = " ".join(["'self'"] + script_hashes)
    return ("default-src 'self'; "
            f"script-src {scripts}; "
            "style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; "
            "manifest-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
            "frame-ancestors 'self'")


def build_pages(site_url: str) -> None:
    os.environ["SITE_URL"] = site_url          # read by web/seo.py at import time
    sys.path.insert(0, str(WEB))
    import seo                                  # noqa: E402

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    hashes: set[tuple[str, ...]] = set()

    def write_page(page, filename: str, indexable: bool = True) -> None:
        document = seo.render_page(page, indexable=indexable)
        hashes.add(tuple(seo.inline_script_hashes(document)))
        (DIST / filename).write_text(document, encoding="utf-8")

    for page in seo.PAGES:
        write_page(page, "index.html" if page.path == "/" else page.path.strip("/") + ".html")
    write_page(seo.NOT_FOUND, "404.html", indexable=False)   # Pages serves it with status 404

    (DIST / "robots.txt").write_text(seo.robots_txt(), encoding="utf-8")
    (DIST / "sitemap.xml").write_text(seo.sitemap_xml(REPO), encoding="utf-8")
    (DIST / "site.webmanifest").write_text(seo.web_manifest(), encoding="utf-8")
    verification = os.environ.get("GOOGLE_SITE_VERIFICATION_FILE", "").strip().lstrip("/")
    if verification and seo.google_verification_file("/" + verification):
        (DIST / verification).write_text(seo.google_verification_file("/" + verification), encoding="utf-8")

    for name in ("style.css", "app.js"):
        shutil.copy2(WEB / name, DIST / name)
    shutil.copytree(WEB / "fonts", DIST / "fonts")
    for folder in ("assets", "document", "docs"):
        shutil.copytree(REPO / folder, DIST / folder)
    shutil.copy2(REPO / "assets" / "cmm.ico", DIST / "favicon.ico")

    # Every page shares the same inline bootstrap script, so one CSP fits all
    # (Pages matches _headers by URL, and a 404 can be served at any URL).
    if len(hashes) != 1:
        raise SystemExit(f"pages have different inline scripts {hashes}; extend _headers per path")
    rules = [("/*", {**SECURITY_HEADERS, "Content-Security-Policy": csp(list(next(iter(hashes))))})]
    rules += [(p, {"Cache-Control": IMMUTABLE}) for p in ("/style.css", "/app.js", "/fonts/*")]
    rules += [(p, {"Cache-Control": STATIC}) for p in ("/assets/*", "/favicon.ico")]
    rules += [("/document/*", {"Cache-Control": STATIC, "X-Robots-Tag": "index, follow"})]
    rules += [(p, {"Cache-Control": HTML}) for p in ("/robots.txt", "/sitemap.xml", "/site.webmanifest")]
    (DIST / "_headers").write_text(
        "".join(f"{path}\n" + "".join(f"  {k}: {v}\n" for k, v in hdrs.items()) for path, hdrs in rules),
        encoding="utf-8")
    (DIST / "_redirects").write_text("/index.html / 301\n", encoding="utf-8")


def build_api() -> None:
    target = API_SRC / "cmm"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(REPO / "cmm", target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(WEB / "compiler_service.py", API_SRC / "compiler_service.py")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site-url", default=os.environ.get("SITE_URL", DEFAULT_SITE_URL),
                    help=f"public URL of the Pages site (default: $SITE_URL or {DEFAULT_SITE_URL})")
    args = ap.parse_args()
    site_url = args.site_url.rstrip("/")
    build_pages(site_url)
    build_api()
    files = sum(1 for p in DIST.rglob("*") if p.is_file())
    print(f"Pages: {files} files in {DIST.relative_to(REPO)} (canonical URL {site_url})")
    print(f"API:   {API_SRC.relative_to(REPO)} ready")


if __name__ == "__main__":
    main()
