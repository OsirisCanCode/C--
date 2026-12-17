"""Server-side rendering of the C-- course (/learn and its lessons).

Pages are complete without JavaScript: every example shows its real output,
every "mistake" shows the diagnostic the compiler really prints, and every
exercise lists its tests. web/learn.js then upgrades the page with in-place
running, an editor and the grader.
"""

from __future__ import annotations

import html
import io
import re
from functools import lru_cache
from typing import List, Optional, Tuple

import course_content as cc
from cmm.analyzer import analyze
from cmm.diagnostic_render import render_diagnostic
from cmm.errors import CmmError
from cmm.interpreter import Interpreter
from cmm.lexer import normalize_source, tokenize
from cmm.parser import parse

# ---------------------------------------------------------------------------
# Icons (one stroke family, matching the rest of the site)
# ---------------------------------------------------------------------------

_SVG = ('<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>')
ICONS = {
    "play": '<path d="M7 4.5v15l12-7.5z"></path>',
    "check": '<path d="M20 6 9 17l-5-5"></path>',
    "x": '<path d="M18 6 6 18M6 6l12 12"></path>',
    "copy": '<rect x="9" y="9" width="13" height="13" rx="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>',
    "reset": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path><path d="M3 3v5h5"></path>',
    "arrow-right": '<path d="M5 12h14M13 6l6 6-6 6"></path>',
    "arrow-left": '<path d="M19 12H5M11 18l-6-6 6-6"></path>',
    "flag": '<path d="M4 22V4"></path><path d="M4 4h12l-2 4 2 4H4"></path>',
    "bulb": '<path d="M9 18h6M10 22h4"></path><path d="M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.2 1 2V17h6v-.3c0-.8.4-1.5 1-2A7 7 0 0 0 12 2z"></path>',
    "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"></path><circle cx="12" cy="12" r="3"></circle>',
    "clock": '<circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path>',
    "terminal": '<path d="m4 17 6-5-6-5"></path><path d="M12 19h8"></path>',
    "alert": '<path d="M12 9v4M12 17h.01"></path><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"></path>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"></path><path d="M4 19.5V21h16"></path>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><path d="m7 10 5 5 5-5"></path><path d="M12 15V3"></path>',
}


def icon(name: str, size: int = 14) -> str:
    return _SVG.format(s=size, p=ICONS[name])


def esc(text: str) -> str:
    return html.escape(text, quote=True)


# ---------------------------------------------------------------------------
# Inline text and syntax highlighting
# ---------------------------------------------------------------------------

_INLINE_RE = re.compile(r"`([^`]+)`|\*\*(.+?)\*\*|\[\[(\d+)\]\]")


def inline(text: str) -> str:
    out, last = [], 0
    for m in _INLINE_RE.finditer(text):
        out.append(esc(text[last:m.start()]))
        if m.group(1) is not None:
            out.append(f"<code>{esc(m.group(1))}</code>")
        elif m.group(2) is not None:
            out.append(f"<strong>{esc(m.group(2))}</strong>")
        else:
            n = m.group(3)
            out.append(f'<span class="callout" data-callout="{n}" aria-hidden="true">{n}</span>')
        last = m.end()
    out.append(esc(text[last:]))
    return "".join(out)


KEYWORDS = {"module", "fn", "main", "let", "mut", "if", "else", "while", "do", "for", "print", "true", "false",
            "return", "switch", "case", "default", "break", "continue", "in", "const", "struct"}
TYPES = {"int", "float", "bool", "string", "array", "list", "stack", "queue", "set", "map"}
BUILTINS = {"input", "parse_int", "parse_float", "str", "to_int", "to_float", "ord", "chr", "abs", "min", "max",
            "sqrt", "pow", "floor", "ceil", "join"}
_HL_RE = re.compile(r'(//[^\n]*)|("(?:[^"\\\n]|\\.)*"?)|(\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)|([A-Za-z_]\w*)'
                    r'|(->|==|!=|<=|>=|&&|\|\||[+\-*/%=<>!])')
CALLOUT_RE = re.compile(r"[ \t]*// \[\[(\d+)\]\][ \t]*$", re.M)


def strip_callouts(source: str) -> str:
    return CALLOUT_RE.sub("", source)


def highlight(source: str) -> str:
    out, last = [], 0
    for m in _HL_RE.finditer(source):
        out.append(esc(source[last:m.start()]))
        text, cls = m.group(0), None
        if m.group(1):
            cls = "token-comment"
        elif m.group(2):
            cls = "token-str"
        elif m.group(3):
            cls = "token-num"
        elif m.group(4):
            if text in KEYWORDS:
                cls = "token-kw"
            elif text in TYPES:
                cls = "token-type"
            elif text in BUILTINS or re.match(r"\s*\(", source[m.end():m.end() + 16]):
                cls = "token-fn"
        elif m.group(5):
            cls = "token-op"
        out.append(f'<span class="{cls}">{esc(text)}</span>' if cls else esc(text))
        last = m.end()
    out.append(esc(source[last:]))
    return "".join(out)


def highlight_with_callouts(source: str) -> str:
    """Highlight code, turning trailing `// [[n]]` comments into numbered callouts."""
    lines = []
    for line in source.rstrip("\n").split("\n"):
        m = CALLOUT_RE.search(line)
        if m:
            body = highlight(line[:m.start()])
            lines.append(f'{body}<span class="callout callout-code" data-callout="{m.group(1)}" '
                         f'aria-hidden="true">{m.group(1)}</span>')
        else:
            lines.append(highlight(line))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Running programs (for diagnostics shown on the page)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=256)
def diagnostic_for(source: str, file: str) -> Tuple[str, str]:
    """Return (stage label, rendered diagnostic) for a program meant to fail."""
    norm = normalize_source(source)
    lines = norm.splitlines(keepends=True)
    try:
        prog = parse(tokenize(norm))
        errors = analyze(prog)
        if errors:
            errors.sort(key=lambda e: (e.line, e.col))
            return "Doesn't compile", render_diagnostic(errors[0], file, lines, help_enabled=True)
        out = io.StringIO()
        Interpreter(out=out, max_steps=100000, stdin=io.StringIO("")).run_program(prog)
        return "Runs", out.getvalue()
    except CmmError as e:
        stage = "Stops while running" if e.code.startswith("R") else "Doesn't compile"
        return stage, render_diagnostic(e, file, lines, help_enabled=True)


_DIAG_HEADER_RE = re.compile(r"^([^\s:]+\.cmm):(\d+):(\d+): ([a-z ]*error): (.*)$")


def render_diag_text(text: str) -> str:
    out = []
    for line in text.rstrip("\n").split("\n"):
        m = _DIAG_HEADER_RE.match(line)
        if m:
            out.append(f'<span class="diag-loc">{esc(m.group(1))}:{m.group(2)}:{m.group(3)}</span>: '
                       f'<span class="diag-kind">{esc(m.group(4))}</span>: {esc(m.group(5))}')
            continue
        if line in ("what went wrong:", "how to fix:"):
            out.append(f'<span class="diag-section">{esc(line)}</span>')
            continue
        caret = re.match(r"^(\s*\|)(\s*)(\^+.*)$", line)
        if caret:
            out.append(f'<span class="diag-gutter">{esc(caret.group(1))}</span>{caret.group(2)}'
                       f'<span class="diag-caret">{esc(caret.group(3))}</span>')
            continue
        src = re.match(r"^(\s*\d*\s*\|)(.*)$", line)
        if src:
            out.append(f'<span class="diag-gutter">{esc(src.group(1))}</span>{esc(src.group(2))}')
            continue
        out.append(esc(line))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Blocks
# ---------------------------------------------------------------------------

def _code_block(block: cc.Block, idx: int) -> str:
    clean = strip_callouts(block.text)
    if not block.run:
        return (f'<figure class="lx-code lx-shell"><figcaption class="lx-code-head">'
                f'<span class="lx-file">{icon("terminal", 13)}{esc(block.file)}</span></figcaption>'
                f'<pre class="lx-pre"><code>{esc(block.text.rstrip())}</code></pre></figure>')
    stdin_html = ""
    if block.stdin:
        stdin_html = (f'<div class="lx-io lx-io-in"><span class="lx-io-label">Input</span>'
                      f'<pre>{esc(block.stdin.rstrip())}</pre></div>')
    return (
        f'<figure class="lx-code" data-example="{idx}">'
        f'<figcaption class="lx-code-head"><span class="lx-file">{esc(block.file)}</span>'
        f'<span class="lx-code-actions">'
        f'<button type="button" class="lx-mini js-only" data-action="copy" aria-label="Copy code">{icon("copy", 13)}</button>'
        f'<button type="button" class="lx-run js-only" data-action="run">{icon("play", 12)}<span>Run</span></button>'
        f'</span></figcaption>'
        f'<pre class="lx-pre"><code>{highlight_with_callouts(block.text)}</code></pre>'
        f'<textarea class="lx-source" hidden>{esc(clean)}</textarea>'
        f'<textarea class="lx-stdin" hidden>{esc(block.stdin)}</textarea>'
        f'{stdin_html}'
        f'<div class="lx-io lx-io-out" aria-live="polite"><span class="lx-io-label">Output</span>'
        f'<pre class="lx-out">{esc(block.output.rstrip())}</pre></div>'
        f'</figure>'
    )


def _diag_block(block: cc.Block) -> str:
    stage, text = diagnostic_for(block.text, block.file)
    return (
        f'<figure class="lx-code lx-mistake">'
        f'<figcaption class="lx-code-head"><span class="lx-file">{esc(block.file)}</span>'
        f'<span class="lx-stage">{icon("alert", 13)}{esc(stage)}</span></figcaption>'
        f'<pre class="lx-pre"><code>{highlight(block.text.rstrip())}</code></pre>'
        f'<div class="lx-io lx-io-diag"><span class="lx-io-label">What C-- says</span>'
        f'<pre class="lx-diag">{render_diag_text(text)}</pre></div>'
        f'</figure>'
    )


def render_blocks(blocks) -> str:
    parts = []
    for i, b in enumerate(blocks):
        if b.kind == "p":
            parts.append(f"<p>{inline(b.text)}</p>")
        elif b.kind == "h":
            anchor = re.sub(r"[^a-z0-9]+", "-", b.text.lower()).strip("-")
            parts.append(f'<h2 id="{anchor}">{inline(b.text)}</h2>')
        elif b.kind == "note":
            parts.append(f'<aside class="lx-note">{icon("bulb", 15)}<p>{inline(b.text)}</p></aside>')
        elif b.kind == "list":
            parts.append("<ul>" + "".join(f"<li>{inline(item)}</li>" for item in b.items) + "</ul>")
        elif b.kind == "code":
            parts.append(_code_block(b, i))
        elif b.kind == "diag":
            parts.append(_diag_block(b))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Course map helpers
# ---------------------------------------------------------------------------

def lesson_url(track: cc.Track, lesson: cc.Lesson) -> str:
    return f"/learn/{track.slug}/{lesson.slug}"


def lesson_number(track: cc.Track, unit_index: int, lesson: cc.Lesson) -> str:
    return f"{unit_index + 1}.{track.units[unit_index].lessons.index(lesson) + 1}"


def exercise_key(track: cc.Track, lesson: cc.Lesson, ex: cc.Exercise) -> str:
    return f"{track.slug}/{lesson.slug}/{ex.id}"


def _neighbours(track: cc.Track, lesson: cc.Lesson):
    flat = track.lessons()
    i = flat.index(lesson)
    prev_l = flat[i - 1] if i > 0 else None
    next_l = flat[i + 1] if i + 1 < len(flat) else None
    return prev_l, next_l


def _unit_bar(track: cc.Track) -> str:
    segs = []
    for ui, unit in enumerate(track.units):
        keys = " ".join(exercise_key(track, l, e) for l in unit.lessons for e in l.exercises)
        segs.append(
            f'<li class="ux-seg ux-w{len(unit.lessons)}" data-keys="{esc(keys)}">'
            f'<span class="ux-fill"></span>'
            f'<span class="ux-label"><span class="ux-num">Unit {ui + 1}</span> {esc(unit.title)}'
            f'<span class="ux-count">{len(unit.lessons)} lessons</span></span></li>'
        )
    return f'<ol class="ux-bar" aria-label="{esc(track.title)} units">' + "".join(segs) + "</ol>"


# ---------------------------------------------------------------------------
# Hub page
# ---------------------------------------------------------------------------

def render_hub() -> str:
    total_lessons = sum(len(t.lessons()) for t in cc.TRACKS)
    total_problems = sum(len(l.exercises) for t in cc.TRACKS for l in t.lessons())
    tracks_html = []
    for track in cc.TRACKS:
        rows = []
        for ui, unit in enumerate(track.units):
            rows.append(f'<tr class="ps-unit"><th colspan="5" scope="rowgroup">'
                        f'<span class="ps-unit-num">Unit {ui + 1}</span>{esc(unit.title)}</th></tr>')
            for lesson in unit.lessons:
                keys = " ".join(exercise_key(track, lesson, e) for e in lesson.exercises)
                n = lesson_number(track, ui, lesson)
                rows.append(
                    f'<tr class="ps-row" data-keys="{esc(keys)}" data-lesson="{track.slug}/{lesson.slug}">'
                    f'<td class="ps-n">{n}</td>'
                    f'<td class="ps-title"><a href="{lesson_url(track, lesson)}">{esc(lesson.title)}</a>'
                    f'<span class="ps-sum">{inline(lesson.summary)}</span></td>'
                    f'<td class="ps-probs">{len(lesson.exercises)}</td>'
                    f'<td class="ps-time">{lesson.minutes} min</td>'
                    f'<td class="ps-status"><span class="ps-state" data-state="todo">Not started</span></td>'
                    f'</tr>'
                )
        problems = sum(len(l.exercises) for l in track.lessons())
        first = track.lessons()[0]
        tracks_html.append(f'''
<section class="ps-track" id="{track.slug}" aria-labelledby="track-{track.slug}">
  <header class="ps-head">
    <div class="ps-head-main">
      <h2 id="track-{track.slug}">{esc(track.title)}</h2>
      <p class="ps-lead">{esc(track.summary)}</p>
      <p class="ps-for">{esc(track.audience)}</p>
    </div>
    <div class="ps-head-side">
      <p class="ps-score" data-track="{track.slug}"><span class="ps-solved">0</span><span class="ps-of">/ {problems} problems solved</span></p>
      <a class="btn btn-secondary ps-start" href="{lesson_url(track, first)}" data-track-start="{track.slug}">Start track {icon("arrow-right", 13)}</a>
    </div>
  </header>
  {_unit_bar(track)}
  <table class="ps-table">
    <thead><tr><th scope="col" class="ps-n">#</th><th scope="col">Lesson</th><th scope="col" class="ps-probs">Problems</th><th scope="col" class="ps-time">Time</th><th scope="col" class="ps-status">Status</th></tr></thead>
    <tbody>{"".join(rows)}</tbody>
  </table>
</section>''')

    return f'''        <section class="tab-view learn-view" id="view-learn" aria-labelledby="learn-title">
            <div class="hub">
                <header class="hub-head">
                    <h1 class="hub-title" id="learn-title">Learn C-- by solving real problems</h1>
                    <p class="hub-lead">{total_lessons} short lessons in two tracks, examples you run in place, and {total_problems} problems graded by the real C-- interpreter. When your program is wrong, you get the same explanation the compiler gives, so you always know what to fix. No account needed: progress stays in this browser.</p>
                </header>
                <aside class="hub-resume js-only" id="hub-resume" hidden aria-live="polite">
                    <span class="hub-flag">{icon("flag", 15)}</span>
                    <div class="hub-resume-text"><span class="hub-resume-label">You stopped here</span>
                    <a class="hub-resume-link" id="hub-resume-link" href="/learn"></a></div>
                    <a class="btn btn-primary" id="hub-resume-btn" href="/learn">Resume {icon("arrow-right", 13)}</a>
                </aside>
                <nav class="hub-choose" aria-label="Choose a track">
                    <a class="hub-path" href="#foundations"><span class="hub-path-q">New to programming?</span><span class="hub-path-a">Start with Foundations {icon("arrow-right", 13)}</span></a>
                    <a class="hub-path" href="#algorithms"><span class="hub-path-q">Comfortable with loops and functions?</span><span class="hub-path-a">Go to Algorithms &amp; Data Structures {icon("arrow-right", 13)}</span></a>
                </nav>
                {"".join(tracks_html)}
                <footer class="hub-foot">
                    <p>Progress is saved only in this browser. <button type="button" class="lx-link js-only" id="hub-reset">Reset my progress</button></p>
                </footer>
            </div>
        </section>
'''


# ---------------------------------------------------------------------------
# Lesson page
# ---------------------------------------------------------------------------

def _exercise_statement(track: cc.Track, lesson: cc.Lesson, ex: cc.Exercise, index: int) -> str:
    key = exercise_key(track, lesson, ex)
    hints = "".join(f'<li hidden>{inline(h)}</li>' for h in ex.hints)
    hidden = "" if index == 0 else " hidden"
    role = f' role="tabpanel" aria-labelledby="tab-{esc(ex.id)}"' if len(lesson.exercises) > 1 else ""
    return f'''
<section class="wb-problem" id="problem-{esc(ex.id)}"{role} data-key="{esc(key)}" data-exercise="{esc(ex.id)}"{hidden}>
  <h2 class="wb-ptitle"><span class="wb-pnum">Problem {index + 1}</span>{esc(ex.title)}</h2>
  <p class="wb-prompt">{inline(ex.prompt)}</p>
  <ol class="wb-hints js-only">{hints}</ol>
  <textarea class="wb-starter" hidden>{esc(ex.starter)}</textarea>
  <textarea class="wb-solution" hidden>{esc(ex.solution)}</textarea>
  <textarea class="wb-stdin" hidden>{esc(ex.tests[0].stdin)}</textarea>
  <noscript><pre class="lx-pre wb-static"><code>{highlight(ex.starter.rstrip())}</code></pre></noscript>
</section>'''


def _exercise_verdict(ex: cc.Exercise, index: int) -> str:
    tests = "".join(
        f'<tr><td class="vt-n">{i + 1}</td><td class="vt-label">{esc(t.label)}</td>'
        f'<td><pre>{esc(t.stdin.rstrip()) or "<span class=vt-none>no input</span>"}</pre></td>'
        f'<td><pre>{esc(t.expected.rstrip()) or "<span class=vt-none>(empty line)</span>"}</pre></td>'
        f'<td class="vt-yours"><pre></pre></td><td class="vt-res"><span class="vt-state" data-state="pending">Not run</span></td></tr>'
        for i, t in enumerate(ex.tests)
    )
    hidden = "" if index == 0 else " hidden"
    return f'''
<section class="wb-verdict" data-exercise="{esc(ex.id)}" aria-live="polite" aria-label="Result for problem {index + 1}"{hidden}>
  <div class="wb-vhead">
    <p class="wb-vword" data-verdict="none">Not submitted</p>
    <p class="wb-vsum">{len(ex.tests)} tests. Submit to run your program on each input and compare its output.</p>
  </div>
  <pre class="wb-vdiag" hidden></pre>
  <div class="wb-vtable-wrap">
    <table class="wb-vtable">
      <thead><tr><th scope="col" class="vt-n">#</th><th scope="col">Test</th><th scope="col">Input</th><th scope="col">Expected</th><th scope="col">Your output</th><th scope="col" class="vt-res">Result</th></tr></thead>
      <tbody>{tests}</tbody>
    </table>
  </div>
</section>'''


def render_lesson(track: cc.Track, unit_index: int, unit: cc.Unit, lesson: cc.Lesson) -> str:
    prev_l, next_l = _neighbours(track, lesson)
    n = lesson_number(track, unit_index, lesson)
    track_keys = " ".join(exercise_key(track, l, e) for l in track.lessons() for e in l.exercises)
    track_total = len(track_keys.split())
    parts = "".join(f"<li><code>{esc(p)}</code></li>" for p in lesson.parts)
    goals = "".join(f"<li>{inline(g)}</li>" for g in lesson.goals)
    tabs = "".join(
        f'<button type="button" class="wb-tab" role="tab" id="tab-{esc(e.id)}" aria-controls="problem-{esc(e.id)}" '
        f'aria-selected="{"true" if i == 0 else "false"}" data-exercise="{esc(e.id)}" '
        f'data-key="{esc(exercise_key(track, lesson, e))}">'
        f'<span class="wb-tab-state" aria-hidden="true"></span><span class="wb-tab-n">{i + 1}</span>{esc(e.title)}</button>'
        for i, e in enumerate(lesson.exercises)
    )
    problems = "".join(_exercise_statement(track, lesson, e, i) for i, e in enumerate(lesson.exercises))
    verdicts = "".join(_exercise_verdict(e, i) for i, e in enumerate(lesson.exercises))
    prev_html = (f'<a class="lx-nav-link lx-prev" href="{lesson_url(track, prev_l)}">{icon("arrow-left", 13)}'
                 f'<span><span class="lx-nav-dir">Previous</span>{esc(prev_l.title)}</span></a>') if prev_l else "<span></span>"
    if next_l:
        next_html = (f'<a class="lx-nav-link lx-next" href="{lesson_url(track, next_l)}">'
                     f'<span><span class="lx-nav-dir">Next lesson</span>{esc(next_l.title)}</span>{icon("arrow-right", 13)}</a>')
    else:
        other = next((t for t in cc.TRACKS if t.slug != track.slug), None)
        next_html = (f'<a class="lx-nav-link lx-next" href="/learn#{other.slug}"><span><span class="lx-nav-dir">Track complete</span>'
                     f'Continue with {esc(other.title)}</span>{icon("arrow-right", 13)}</a>') if other else ""

    return f'''        <section class="tab-view learn-view lesson-view" id="view-learn" aria-labelledby="lesson-title"
                 data-track="{track.slug}" data-lesson="{lesson.slug}" data-lesson-title="{esc(n + " " + lesson.title)}">
            <div class="lx-bar">
                <nav class="lx-crumbs" aria-label="Breadcrumb">
                    <a href="/learn">Learn</a><span aria-hidden="true">/</span>
                    <a href="/learn#{track.slug}">{esc(track.title)}</a><span aria-hidden="true">/</span>
                    <span class="lx-crumb-unit">Unit {unit_index + 1} · {esc(unit.title)}</span><span aria-hidden="true">/</span>
                    <span aria-current="page">{n} {esc(lesson.title)}</span>
                </nav>
                <div class="lx-progress" data-keys="{esc(track_keys)}">
                    <span class="lx-progress-track" aria-hidden="true"><span class="lx-progress-fill"></span></span>
                    <span class="lx-progress-text"><span class="lx-progress-solved">0</span> of {track_total} solved</span>
                </div>
                <button type="button" class="btn btn-primary lx-jump js-only" id="lx-jump">Problem {icon("arrow-right", 13)}</button>
            </div>
            <div class="lx-split">
                <article class="lx-read" id="lesson-reading">
                    <div class="lx-col">
                        <h1 class="lx-title" id="lesson-title">{esc(lesson.title)}</h1>
                        <p class="lx-meta">
                            <span>{icon("clock", 13)}{lesson.minutes} min</span>
                            <span>{len(lesson.exercises)} {"problem" if len(lesson.exercises) == 1 else "problems"}</span>
                            <span>Lesson {n} of {esc(track.title)}</span>
                        </p>
                        <p class="lx-summary">{inline(lesson.summary)}</p>
                        <div class="lx-brief">
                            <div><h2 class="lx-brief-h">You will</h2><ul class="lx-goals">{goals}</ul></div>
                            <div><h2 class="lx-brief-h">New in this lesson</h2><ul class="lx-parts">{parts}</ul></div>
                        </div>
                        <div class="lx-body">
{render_blocks(lesson.blocks)}
                        </div>
                        <div class="lx-cta js-only">
                            <p>Ready? Solve {"the problem" if len(lesson.exercises) == 1 else f"the {len(lesson.exercises)} problems"} in the workbench to finish this lesson.</p>
                            <button type="button" class="btn btn-secondary" id="lx-goto-problem">Go to the problem {icon("arrow-right", 13)}</button>
                        </div>
                        <nav class="lx-nav" aria-label="Lesson navigation">{prev_html}{next_html}</nav>
                    </div>
                </article>
                <aside class="wb" id="workbench" aria-label="Workbench">
                    {f'<div class="wb-tabs" role="tablist" aria-label="Problems">{tabs}</div>' if len(lesson.exercises) > 1 else ""}
                    {problems}
                    <div class="wb-editor js-only">
                        <div class="wb-ehead">
                            <span class="wb-file" id="wb-file">solution.cmm</span>
                            <span class="wb-saved" id="wb-saved">Saved</span>
                            <span class="wb-eactions">
                                <button type="button" class="btn btn-ghost btn-icon-only" id="wb-reset" title="Reset to the starter code" aria-label="Reset to the starter code">{icon("reset", 14)}</button>
                                <button type="button" class="btn btn-ghost" id="wb-hint">{icon("bulb", 13)}<span>Hint</span></button>
                                <button type="button" class="btn btn-ghost" id="wb-solution" hidden>{icon("eye", 13)}<span>Solution</span></button>
                                <button type="button" class="btn btn-secondary" id="wb-run" title="Run with the first test's input">{icon("play", 12)}<span>Run</span></button>
                                <button type="button" class="btn btn-primary" id="wb-submit" title="Submit (Ctrl+Enter)">{icon("check", 13)}<span>Submit</span><kbd class="kbd wb-kbd" data-mod-key>Ctrl ↵</kbd></button>
                            </span>
                        </div>
                        <div class="wb-code">
                            <div class="wb-gutter" aria-hidden="true"><div class="wb-gutter-inner" id="wb-gutter"></div></div>
                            <div class="wb-surface">
                                <pre class="wb-highlight" id="wb-highlight" aria-hidden="true"></pre>
                                <textarea class="wb-input" id="wb-input" spellcheck="false" autocapitalize="off" autocomplete="off" aria-label="Your solution"></textarea>
                            </div>
                        </div>
                        <div class="wb-runout" id="wb-runout" hidden>
                            <div class="wb-runout-head"><span>Run output</span><span class="wb-runout-in" id="wb-runout-in"></span>
                            <button type="button" class="lx-mini" id="wb-runout-close" aria-label="Close run output">{icon("x", 13)}</button></div>
                            <pre id="wb-runout-text"></pre>
                        </div>
                    </div>
                    <div class="wb-results">{verdicts}</div>
                    <nav class="lx-nav lx-nav-after" aria-label="Lesson navigation, after the problem">{prev_html}{next_html}</nav>
                </aside>
            </div>
        </section>
'''
