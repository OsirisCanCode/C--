#!/usr/bin/env python3
"""Build document/C-Minus-Minus-Handbook.pdf from the handbook chapters in web/handbook/.

The PDF and the /handbook web pages come from the same Markdown, rendered by
web/handbook_render.py. Printing needs Node 22+ and Google Chrome (see
scripts/print_pdf.mjs). Run after editing a chapter, then commit the PDF:

    python3 scripts/build_handbook_pdf.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WEB = REPO / "web"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(WEB))

import handbook_render as hr  # noqa: E402

OUT = REPO / "document" / hr.PDF_FILENAME
STAMP = REPO / "document" / "C-Minus-Minus-Handbook.source.sha256"


def source_hash() -> str:
    """Fingerprint of the chapters the PDF was built from (tests compare it to the current chapters)."""
    import hashlib
    h = hashlib.sha256()
    for path in sorted((WEB / "handbook").glob("*.md")):
        text = path.read_bytes().replace(b"\r\n", b"\n")  # Windows checkouts may use CRLF
        h.update(path.name.encode() + b"\0" + text + b"\0")
    return h.hexdigest()

PRINT_CSS = """
@page { size: A4; margin: 18mm 17mm 20mm; }
@page :first { margin: 0; }
html, body { height: auto !important; overflow: visible !important; display: block !important; background: #fff; }
body.print-doc { font-size: 10.5pt; color: var(--text); -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.print-doc .lx-body { --read: 10.5pt; --read-lh: 1.6; }
.print-doc .lx-body > * { max-width: none; }
.print-doc code { font: 500 .88em var(--mono); color: var(--text); background: var(--raised); border: 1px solid var(--line); padding: 0 4px; border-radius: 3px; }
.print-doc .lx-pre, .print-doc .lx-io pre, .print-doc .lx-diag { white-space: pre-wrap !important; overflow: visible !important; }
.print-doc .lx-pre { font-size: 9pt; line-height: 14pt; padding: 10px 12px; }
.print-doc .lx-pre code { background: none; border: 0; padding: 0; }
/* Code is printed exactly as typed: no ligatures (the font shorthand above resets them) */
.print-doc code, .print-doc pre { font-variant-ligatures: none; font-feature-settings: "liga" 0, "calt" 0; }
.print-doc .lx-io { padding: 7px 12px 9px; grid-template-columns: 70px 1fr; }
.print-doc .lx-io pre { font-size: 8.6pt; line-height: 13pt; }
.print-doc .lx-diag { font-size: 8.4pt !important; line-height: 12.5pt !important; }
.print-doc .lx-code, .print-doc .hb-table, .print-doc .lx-note, .print-doc tr { break-inside: avoid; }
.print-doc .lx-body > h2, .print-doc .lx-body > h3 { break-after: avoid; }
.print-doc .lx-body > h2 { font-size: 15pt; margin-top: 26px; }
.print-doc .hb-table table { font-size: 9.5pt; }
.print-doc a { color: inherit; text-decoration: none; }

.cover {
  height: 297mm; padding: 30mm 22mm 26mm; break-after: page; display: flex; flex-direction: column;
  background: #09090b; color: #f4f4f5;
}
.cover-brand { display: flex; align-items: baseline; gap: 12px; font-size: 12pt; color: #a8a8b2; }
.cover-mark { font: 700 22pt var(--mono); color: #f4f4f5; letter-spacing: -.04em; }
.cover-mark span { color: #7c9cff; }
.cover-title { margin-top: auto; font-size: 44pt; font-weight: 720; letter-spacing: -.04em; line-height: 1.02; }
.cover-sub { margin-top: 14px; max-width: 120mm; font-size: 14pt; line-height: 1.45; color: #a8a8b2; }
.cover-meta { margin-top: 26mm; display: grid; gap: 10px; padding-top: 16px; border-top: 1px solid #2a2a31; }
.cover-meta div { display: grid; grid-template-columns: 30mm 1fr; font-size: 10pt; }
.cover-meta dt { color: #8b8b95; }
.cover-meta dd { color: #f4f4f5; }

.toc-page { break-after: page; }
.print-toc { list-style: none; margin-top: 18px; border-top: 1px solid var(--line); }
.print-toc li { padding: 9px 0; border-bottom: 1px solid var(--line); }
.print-toc a { display: flex; gap: 12px; font-size: 12pt; font-weight: 600; color: var(--text); }
.pt-num { width: 9mm; font: 600 11pt var(--mono); color: var(--text-3); }
.pt-sum { display: block; margin: 2px 0 0 calc(9mm + 12px); font-size: 9.5pt; color: var(--text-3); }

.pc { break-before: page; }
.pc-num { font-size: 10pt; font-weight: 600; color: var(--text-3); }
.pc-title { margin-top: 6px; font-size: 26pt; font-weight: 700; letter-spacing: -.035em; line-height: 1.1; }
.pc-sum { margin: 8px 0 14px; font-size: 11.5pt; line-height: 1.5; color: var(--text-2); padding-bottom: 14px; border-bottom: 1px solid var(--line); }
"""


def main() -> None:
    css = (WEB / "style.css").read_text(encoding="utf-8")
    css = css.replace('url("/fonts/', f'url("{(WEB / "fonts").as_uri()}/').replace("url(/fonts/", f'url({(WEB / "fonts").as_uri()}/')
    doc = hr.render_print_document(css, PRINT_CSS)
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "handbook.html"
        html.write_text(doc, encoding="utf-8")
        OUT.parent.mkdir(exist_ok=True)
        subprocess.run(["node", str(REPO / "scripts" / "print_pdf.mjs"), str(html), str(OUT),
                        f"The C-- Handbook · v{hr.VERSION}"], check=True)
    STAMP.write_text(source_hash() + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(REPO)}: {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
