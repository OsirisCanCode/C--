"""HTML for the C-- Handbook: the /handbook contents page, one page per chapter,
and a single print document that headless Chrome turns into the PDF.

Code examples reuse the course's blocks (course_render), so a handbook example
looks and runs exactly like a course example."""

from __future__ import annotations

import re
from typing import List

import course_render as cr
import handbook_content as hc

PDF_FILENAME = "C-Minus-Minus-Handbook.pdf"
VERSION = "0.2.0"

_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def inline(text: str) -> str:
    """course_render.inline plus [label](url) links."""
    out, pos = [], 0
    for m in _LINK_RE.finditer(text):
        out.append(cr.inline(text[pos:m.start()]))
        href = m.group(2)
        external = href.startswith("http")
        attrs = ' target="_blank" rel="noopener"' if external else ""
        out.append(f'<a href="{cr.esc(href)}"{attrs}>{cr.inline(m.group(1))}</a>')
        pos = m.end()
    out.append(cr.inline(text[pos:]))
    return "".join(out)


def _table(block: hc.Block) -> str:
    head, *rows = block.rows
    th = "".join(f'<th scope="col">{inline(c)}</th>' for c in head)
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="hb-table"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def _shell(block: hc.Block) -> str:
    return (f'<figure class="lx-code lx-shell"><figcaption class="lx-code-head">'
            f'<span class="lx-file">{cr.icon("terminal", 13)}{cr.esc(block.file)}</span>'
            f'<span class="lx-code-actions"><button type="button" class="lx-mini js-only" data-action="copy-shell" '
            f'aria-label="Copy commands">{cr.icon("copy", 13)}</button></span></figcaption>'
            f'<pre class="lx-pre"><code>{cr.esc(block.text.rstrip())}</code></pre></figure>')


def render_blocks(blocks, for_print: bool = False) -> str:
    parts: List[str] = []
    for i, b in enumerate(blocks):
        if b.kind == "p":
            parts.append(f"<p>{inline(b.text)}</p>")
        elif b.kind == "h":
            parts.append(f'<h2 id="{hc.anchor(b.text)}">{inline(b.text)}</h2>')
        elif b.kind == "h3":
            parts.append(f'<h3 id="{hc.anchor(b.text)}">{inline(b.text)}</h3>')
        elif b.kind == "note":
            parts.append(f'<aside class="lx-note">{cr.icon("bulb", 15)}<p>{inline(b.text)}</p></aside>')
        elif b.kind in ("list", "olist"):
            tag = "ol" if b.kind == "olist" else "ul"
            parts.append(f"<{tag}>" + "".join(f"<li>{inline(item)}</li>" for item in b.items) + f"</{tag}>")
        elif b.kind == "table":
            parts.append(_table(b))
        elif b.kind == "code":
            parts.append(cr._code_block(b, i))
        elif b.kind == "diag":
            parts.append(cr._diag_block(b))
        elif b.kind == "shell":
            parts.append(_shell(b))
    html = "\n".join(parts)
    if for_print:
        # The PDF has no buttons and no hidden editor sources
        html = re.sub(r'<span class="lx-code-actions">.*?</span></figcaption>', "</figcaption>", html, flags=re.S)
        html = re.sub(r'<textarea class="lx-(source|stdin)" hidden>.*?</textarea>', "", html, flags=re.S)
    return html


# ---------------------------------------------------------------------------
# Web pages
# ---------------------------------------------------------------------------

def _chapter_list(current: hc.Chapter = None) -> str:
    items = []
    for c in hc.chapters():
        cur = ' aria-current="page"' if current is not None and c.slug == current.slug else ""
        items.append(f'<li><a href="{c.path}"{cur}><span class="hb-num">{c.number}</span>{cr.esc(c.title)}</a></li>')
    return f'<ol class="hb-chapters">{"".join(items)}</ol>'


def _chapter_nav(current: hc.Chapter = None) -> str:
    return (f'<nav class="hb-side" aria-label="Handbook chapters">'
            f'<a class="hb-side-title" href="/handbook">The C-- Handbook</a>'
            f'{_chapter_list(current)}'
            f'<a class="hb-side-pdf" href="/document/{PDF_FILENAME}" target="_blank" rel="noopener">'
            f'{cr.icon("download", 13)}Download PDF</a></nav>')


def render_index() -> str:
    chapters = hc.chapters()
    rows = "".join(
        f'<li><a class="hb-toc-row" href="{c.path}"><span class="hb-toc-num">{c.number}</span>'
        f'<span class="hb-toc-text"><span class="hb-toc-title">{cr.esc(c.title)}</span>'
        f'<span class="hb-toc-sum">{cr.esc(c.summary)}</span></span>'
        f'<span class="hb-toc-arrow">{cr.icon("arrow-right", 15)}</span></a></li>'
        for c in chapters
    )
    return f'''        <section class="tab-view handbook-view" id="view-handbook" aria-labelledby="handbook-title">
            <div class="content-wrapper hb-index">
                <div class="doc-header hb-index-head">
                    <div>
                        <h1 class="doc-title" id="handbook-title">The C-- Handbook</h1>
                        <p class="doc-lead">The whole language, explained in plain words. Start at chapter 1 if you are new to programming; every example runs right on the page.</p>
                    </div>
                    <div class="hb-index-actions">
                        <a class="btn btn-primary" href="{chapters[0].path}">Start reading</a>
                        <a class="btn btn-secondary" href="/document/{PDF_FILENAME}" target="_blank" rel="noopener">{cr.icon("download", 13)}<span>Download PDF</span></a>
                    </div>
                </div>
                <ol class="hb-toc">{rows}</ol>
            </div>
        </section>
'''


def render_chapter(chapter: hc.Chapter) -> str:
    chapters = hc.chapters()
    prev = chapters[chapter.number - 2] if chapter.number > 1 else None
    nxt = chapters[chapter.number] if chapter.number < len(chapters) else None
    pager = '<nav class="hb-pager" aria-label="Previous and next chapter">'
    pager += (f'<a class="hb-pager-link" href="{prev.path}" rel="prev"><span class="hb-pager-dir">{cr.icon("arrow-left", 13)} Previous</span>'
              f'<span class="hb-pager-title">{cr.esc(prev.title)}</span></a>' if prev else '<span></span>')
    pager += (f'<a class="hb-pager-link hb-pager-next" href="{nxt.path}" rel="next"><span class="hb-pager-dir">Next {cr.icon("arrow-right", 13)}</span>'
              f'<span class="hb-pager-title">{cr.esc(nxt.title)}</span></a>' if nxt else '<span></span>')
    pager += "</nav>"
    on_page = ""
    if chapter.sections:
        links = "".join(f'<li><a href="#{a}">{inline(t)}</a></li>' for a, t in chapter.sections)
        on_page = f'<nav class="hb-onpage" aria-label="On this page"><p class="hb-onpage-title">On this page</p><ol>{links}</ol></nav>'
    return f'''        <section class="tab-view handbook-view" id="view-handbook-chapter" aria-labelledby="chapter-title">
            <div class="hb-layout">
                {_chapter_nav(chapter)}
                <article class="hb-article">
                    <details class="hb-mobile-toc">
                        <summary>Chapter {chapter.number} of {len(chapters)}: all chapters</summary>
                        {_chapter_list(chapter)}
                    </details>
                    <header class="hb-head">
                        <p class="hb-crumb"><a href="/handbook">Handbook</a> <span aria-hidden="true">/</span> Chapter {chapter.number}</p>
                        <h1 class="hb-title" id="chapter-title">{cr.esc(chapter.title)}</h1>
                        <p class="hb-summary">{cr.esc(chapter.summary)}</p>
                    </header>
                    <div class="lx-body hb-body">
{render_blocks(chapter.blocks)}
                    </div>
                    {pager}
                </article>
                {on_page}
            </div>
        </section>
'''


# ---------------------------------------------------------------------------
# Print document (PDF)
# ---------------------------------------------------------------------------

def render_print_document(stylesheet: str, print_css: str) -> str:
    chapters = hc.chapters()
    toc = "".join(
        f'<li><a href="#ch-{c.slug}"><span class="pt-num">{c.number}</span><span class="pt-title">{cr.esc(c.title)}</span></a>'
        f'<span class="pt-sum">{cr.esc(c.summary)}</span></li>'
        for c in chapters
    )
    body = "".join(
        f'<section class="pc" id="ch-{c.slug}"><p class="pc-num">Chapter {c.number}</p>'
        f'<h1 class="pc-title">{cr.esc(c.title)}</h1><p class="pc-sum">{cr.esc(c.summary)}</p>'
        f'<div class="lx-body hb-body">{render_blocks(c.blocks, for_print=True)}</div></section>'
        for c in chapters
    )
    return f'''<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<title>The C-- Handbook</title>
<style>
{stylesheet}
{print_css}
</style>
</head>
<body class="print-doc">
<section class="cover">
    <div class="cover-brand"><span class="cover-mark">C<span>--</span></span> <span>C Minus Minus</span></div>
    <h1 class="cover-title">The C-- Handbook</h1>
    <p class="cover-sub">A memory-safe programming language with C&rsquo;s explicit style, explained simply.</p>
    <dl class="cover-meta">
        <div><dt>Version</dt><dd>{VERSION}</dd></div>
        <div><dt>Authors</dt><dd>Ronit Mexson, Mit Kumar Raju Panchal, Garv Gupta</dd></div>
        <div><dt>Online</dt><dd>cmm.ronitmesxon.xyz/handbook</dd></div>
    </dl>
</section>
<section class="toc-page">
    <h1 class="pc-title">Contents</h1>
    <ol class="print-toc">{toc}</ol>
</section>
{body}
</body>
</html>
'''
