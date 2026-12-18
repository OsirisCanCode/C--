"""Product pages: Get started, Changelog (Markdown in web/pages/) and the
Examples gallery (built from the playground's example programs)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Dict, Tuple

import course_render as cr
import handbook_content as hc
import handbook_render as hr
from compiler_service import SAMPLE_PRESETS

PAGES_DIR = Path(__file__).resolve().parent / "pages"


@lru_cache(maxsize=None)
def markdown_page(slug: str) -> Tuple[str, str, Tuple[hc.Block, ...]]:
    """(title, summary, blocks) of web/pages/<slug>.md."""
    path = PAGES_DIR / f"{slug}.md"
    meta, body = hc._split_header(path.read_text(encoding="utf-8"), path.name)
    return meta["title"], meta["summary"], hc.parse_body(body, path.name)


def render_markdown_page(slug: str, tab: str) -> str:
    title, summary, blocks = markdown_page(slug)
    return f'''        <section class="tab-view doc-page" id="view-{tab}" aria-labelledby="{tab}-title">
            <div class="content-wrapper doc-narrow">
                <div class="doc-header">
                    <h1 class="doc-title" id="{tab}-title">{cr.esc(title)}</h1>
                    <p class="doc-lead">{cr.esc(summary)}</p>
                </div>
                <div class="lx-body hb-body">
{hr.render_blocks(blocks)}
                </div>
            </div>
        </section>
'''


# Plain-language descriptions and topics for the gallery, keyed like SAMPLE_PRESETS.
EXAMPLE_COPY: Dict[str, Tuple[str, str, Tuple[str, ...]]] = {
    "factorial": ("Factorial with recursion",
                  "A function that calls itself to compute 6! = 720, with typed inputs and a typed result.",
                  ("functions", "recursion")),
    "collections": ("Growing lists",
                    "Add, remove, insert and search items in a list that grows and shrinks as the program runs.",
                    ("lists",)),
    "stack_queue": ("Stacks and queues",
                    "Last-in-first-out and first-in-first-out containers, with no pointers to manage.",
                    ("stacks", "queues")),
    "value_semantics": ("Copies, not shared data",
                        "Shows that copying or passing a collection gives an independent copy, so two names never change each other.",
                        ("collections", "safety")),
    "switch_matching": ("Choosing with switch",
                        "Pick between many cases on numbers and on text, with a default for everything else.",
                        ("switch", "decisions")),
    "transpile_demo": ("Ready for C",
                       "A small program written to show off the C99 compiler: press Transpile C99 to see the C it produces.",
                       ("C99", "compiling")),
    "error_diagnostic": ("A helpful error",
                         "Contains a deliberate typo, so you can see how C-- explains the mistake and suggests the fix.",
                         ("errors",)),
    "algorithms_bfs": ("Shortest path in a maze",
                       "Breadth-first search over a grid with a queue, finding the shortest way out.",
                       ("algorithms", "grids", "queues")),
    "maps_structs": ("Maps, sets and structs",
                     "Count words with a map, remove duplicates with a set, and rank records stored in structs.",
                     ("maps", "sets", "structs")),
}


def _preview(code: str, lines: int = 12) -> str:
    rows = code.rstrip("\n").split("\n")
    shown = rows[:lines]
    more = len(rows) - len(shown)
    tail = f'<span class="ex-more">+ {more} more lines</span>' if more > 0 else ""
    return f'<pre class="ex-code"><code>{cr.highlight(chr(10).join(shown))}</code></pre>{tail}'


def render_examples() -> str:
    cards = []
    for key, preset in SAMPLE_PRESETS.items():
        title, desc, topics = EXAMPLE_COPY.get(key, (preset["title"], preset.get("description", ""), ()))
        tags = "".join(f'<li>{cr.esc(t)}</li>' for t in topics)
        cards.append(f'''                <article class="ex-card" id="{key}">
                    <div class="ex-text">
                        <h2 class="ex-title">{cr.esc(title)}</h2>
                        <p class="ex-desc">{cr.esc(desc)}</p>
                        <ul class="ex-tags" aria-label="Topics">{tags}</ul>
                    </div>
                    <div class="ex-window">{_preview(preset["code"])}</div>
                    <a class="ex-open" href="/playground?example={key}">{cr.icon("play", 12)}<span>Open in playground</span></a>
                </article>''')
    return f'''        <section class="tab-view doc-page" id="view-examples" aria-labelledby="examples-title">
            <div class="content-wrapper">
                <div class="doc-header">
                    <h1 class="doc-title" id="examples-title">Examples</h1>
                    <p class="doc-lead">Complete C-- programs you can read, run and change. Open any of them in the playground; nothing to install.</p>
                </div>
                <div class="ex-grid">
{chr(10).join(cards)}
                </div>
            </div>
        </section>
'''
