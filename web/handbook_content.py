"""The C-- Handbook: chapters written in a small Markdown dialect in web/handbook/.

One source feeds the /handbook web pages and the downloadable PDF.

Each chapter file starts with a header, then a line with three dashes:

    title: Your first program
    summary: One sentence shown in the table of contents.
    ---

The body supports:

    ## Heading            a section (gets an anchor)
    ### Subheading
    plain lines          a paragraph; `code`, **bold** and [links](/url) inline
    - item / 1. item     lists
    > text               a note
    | a | b |            a table (first row is the header, second the divider)
    ```cmm               a runnable example (optional: ```cmm name.cmm)
    ```input             input fed to the example above (optional)
    ```output            what the example prints (required after a runnable example)
    ```cmm-error         a program that fails; the page shows the real diagnostic
    ```sh                terminal commands (not run)

Tests run every example and check it prints exactly its output block, and that
every cmm-error example really fails.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import List, Tuple

HANDBOOK_DIR = Path(__file__).resolve().parent / "handbook"


@dataclass(frozen=True)
class Block:
    kind: str            # p | h | h3 | note | list | olist | table | code | diag | shell
    text: str = ""
    items: tuple = ()
    rows: tuple = ()     # table: tuple of tuples, first is the header
    output: str = ""
    file: str = ""
    run: bool = True
    stdin: str = ""


@dataclass(frozen=True)
class Chapter:
    number: int
    slug: str
    title: str
    summary: str
    blocks: Tuple[Block, ...]

    @property
    def path(self) -> str:
        return f"/handbook/{self.slug}"

    @property
    def sections(self) -> List[Tuple[str, str]]:
        """(anchor, title) for every ## heading, for the on-page contents."""
        return [(anchor(b.text), b.text) for b in self.blocks if b.kind == "h"]


def anchor(text: str) -> str:
    plain = re.sub(r"[`*]", "", text)
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


_FENCE = re.compile(r"^```([a-z-]*)\s*(\S*)\s*$")


def _split_header(text: str, name: str) -> Tuple[dict, str]:
    head, sep, body = text.partition("\n---\n")
    if not sep:
        raise ValueError(f"{name}: missing '---' after the header")
    meta = {}
    for line in head.strip().splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    for key in ("title", "summary"):
        if not meta.get(key):
            raise ValueError(f"{name}: header needs '{key}:'")
    return meta, body


def parse_body(body: str, name: str = "chapter") -> Tuple[Block, ...]:
    lines = body.splitlines()
    blocks: List[Block] = []
    para: List[str] = []
    i = 0

    def flush() -> None:
        if para:
            blocks.append(Block("p", " ".join(s.strip() for s in para)))
            para.clear()

    while i < len(lines):
        line = lines[i]
        fence = _FENCE.match(line)
        if fence:
            flush()
            kind, arg = fence.group(1), fence.group(2)
            j = i + 1
            content: List[str] = []
            while j < len(lines) and lines[j].rstrip() != "```":
                content.append(lines[j])
                j += 1
            if j >= len(lines):
                raise ValueError(f"{name}: unclosed ``` fence starting at line {i + 1}")
            text = "\n".join(content) + "\n"
            i = j + 1
            if kind == "cmm":
                blocks.append(Block("code", text, file=arg or "example.cmm"))
            elif kind == "cmm-error":
                blocks.append(Block("diag", text, file=arg or "mistake.cmm"))
            elif kind == "sh":
                blocks.append(Block("shell", text, file=arg or "Terminal", run=False))
            elif kind in ("input", "output"):
                if not blocks or blocks[-1].kind != "code":
                    raise ValueError(f"{name}: ```{kind} must follow a ```cmm example (line {i})")
                prev = blocks.pop()
                if kind == "input":
                    blocks.append(Block("code", prev.text, file=prev.file, stdin=text))
                else:
                    blocks.append(Block("code", prev.text, file=prev.file, stdin=prev.stdin, output=text))
            else:
                raise ValueError(f"{name}: unknown fence ```{kind}")
            continue
        stripped = line.strip()
        if not stripped:
            flush()
        elif stripped.startswith("### "):
            flush()
            blocks.append(Block("h3", stripped[4:]))
        elif stripped.startswith("## "):
            flush()
            blocks.append(Block("h", stripped[3:]))
        elif stripped.startswith("> "):
            flush()
            note = [stripped[2:]]
            while i + 1 < len(lines) and lines[i + 1].strip().startswith("> "):
                i += 1
                note.append(lines[i].strip()[2:])
            blocks.append(Block("note", " ".join(note)))
        elif re.match(r"^(- |\d+\. )", stripped):
            flush()
            ordered = not stripped.startswith("- ")
            items = []
            while i < len(lines) and re.match(r"^\s*(- |\d+\. )", lines[i]):
                item = re.sub(r"^\s*(- |\d+\. )", "", lines[i]).strip()
                # continuation lines indented under the item
                while i + 1 < len(lines) and lines[i + 1].startswith("  ") and not re.match(r"^\s*(- |\d+\. )", lines[i + 1]):
                    i += 1
                    item += " " + lines[i].strip()
                items.append(item)
                i += 1
            blocks.append(Block("olist" if ordered else "list", items=tuple(items)))
            continue
        elif stripped.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = lines[i].strip()[1:]
                row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", row)]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(tuple(c.replace("\\|", "|") for c in cells))
                i += 1
            blocks.append(Block("table", rows=tuple(rows)))
            continue
        else:
            para.append(line)
        i += 1
    flush()
    for b in blocks:
        if b.kind == "code" and not b.output:
            raise ValueError(f"{name}: example {b.file} has no ```output block")
    return tuple(blocks)


@lru_cache(maxsize=1)
def chapters() -> Tuple[Chapter, ...]:
    out = []
    for n, path in enumerate(sorted(HANDBOOK_DIR.glob("[0-9][0-9]-*.md")), start=1):
        meta, body = _split_header(path.read_text(encoding="utf-8"), path.name)
        slug = path.stem.split("-", 1)[1]
        out.append(Chapter(n, slug, meta["title"], meta["summary"], parse_body(body, path.name)))
    return tuple(out)


def chapter_by_slug(slug: str):
    for c in chapters():
        if c.slug == slug:
            return c
    return None
