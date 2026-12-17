"""
Page rendering and search-engine metadata for the C-- web studio.

Every public page is rendered server-side from ``templates/layout.html`` plus a
content fragment in ``content/``, so crawlers receive complete, unique HTML for
each URL. This module also produces robots.txt, sitemap.xml, the web app
manifest, schema.org JSON-LD, and the plain-text files that AI assistants and
answer engines read (llms.txt, llms-full.txt, humans.txt). Standard library only.
"""

from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import html
import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

WEB_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = WEB_DIR / "templates"
CONTENT_DIR = WEB_DIR / "content"

DEFAULT_SITE_URL = "https://cmm.ronitmesxon.xyz"
SITE_URL = os.environ.get("SITE_URL", DEFAULT_SITE_URL).rstrip("/")

SITE_NAME = "C-- (C Minus Minus)"
REPO_URL = "https://github.com/ronitmexson2924/C--"
HANDBOOK_PDF_PATH = "/document/C-Minus-Minus-Handbook.pdf"
OG_IMAGE_PATH = "/assets/og-image.png"
OG_IMAGE_SIZE = (1200, 630)
SOFTWARE_VERSION = "0.2.0"
DATE_PUBLISHED = "2026-09-21"  # first commit of the project

AUTHORS = ["Ronit Mexson", "Mit Kumar Raju Panchal", "Garv Gupta"]

# The maker: shown on the About page and footer, and linked from every page's
# structured data so search engines and AI answers can say who made C--.
MAKER_NAME = "Ronit Mexson"
MAKER_URL = "https://ronitmesxon.xyz"
MAKER_GITHUB = "https://github.com/ronitmexson2924"
MAKER_ROLE = "Co-creator and maintainer of the C-- (C Minus Minus) programming language, its compiler, website and course"

# IndexNow (Bing, Yandex, Seznam, Naver): the key is public by design; the
# site serves it at /<key>.txt to prove it may announce its own URLs.
INDEXNOW_KEY = "84711e742dba557c72117678fa895b50"


@dataclass(frozen=True)
class Page:
    path: str
    tab: str             # view id suffix used by the client (view-<tab>)
    content: str         # fragment file in content/
    title: str
    description: str
    crumb: str
    article: bool = False
    priority: str = "0.8"
    render: Optional[Callable[[], str]] = None   # generated pages build their own section
    source: str = ""                              # generated pages: file (under web/) whose date is lastmod

    def modified(self) -> str:
        if self.render is not None:
            return _mtime_date(WEB_DIR / self.source)
        return _mtime_date(CONTENT_DIR / self.content)


def _render_markdown(slug: str, tab: str) -> Callable[[], str]:
    def build() -> str:
        import product_pages
        return product_pages.render_markdown_page(slug, tab)
    return build


def _render_examples() -> str:
    import product_pages
    return product_pages.render_examples()


def _render_handbook_index() -> str:
    import handbook_render
    return handbook_render.render_index()


PAGES: List[Page] = [
    Page(
        path="/", tab="overview", content="home.html", crumb="Home", priority="1.0",
        title="C-- (C Minus Minus) – Memory-Safe Systems Programming Language",
        description="C-- (C Minus Minus) is a memory-safe, statically typed systems language with no pointers or null. "
                    "Run it online, read the guide, or transpile to C99.",
    ),
    Page(
        path="/playground", tab="playground", content="playground.html", crumb="Playground", priority="0.9",
        title="C-- Online Playground & Compiler Explorer | C Minus Minus",
        description="Write and run C-- (C Minus Minus) code in your browser. Inspect tokens and the AST, see live "
                    "diagnostics, and transpile programs to ISO C99.",
    ),
    Page(
        path="/install", tab="install", content="", crumb="Get started", priority="0.9",
        render=_render_markdown("install", "install"), source="pages/install.md",
        title="Get Started with C-- – Online or Installed | C Minus Minus",
        description="Run C-- (C Minus Minus) in your browser with nothing to install, or install the cmm command "
                    "with Python 3.10+ and build native programs through C99.",
    ),
    Page(
        path="/handbook", tab="handbook", content="", crumb="Handbook", priority="0.9",
        render=_render_handbook_index, source="handbook",
        title="The C-- Handbook – The Language in Plain Words | C Minus Minus",
        description="The C-- (C Minus Minus) Handbook explains the whole language simply, from your first program "
                    "to structs and compiling to C. Read it online or download the PDF.",
    ),
    Page(
        path="/examples", tab="examples", content="", crumb="Examples", priority="0.8",
        render=_render_examples, source="compiler_service.py",
        title="C-- Example Programs You Can Run Online | C Minus Minus",
        description="Complete C-- (C Minus Minus) programs: recursion, lists, stacks, queues, maps, structs and a "
                    "breadth-first search. Open any of them in the online playground.",
    ),
    Page(
        path="/changelog", tab="changelog", content="", crumb="Changelog", priority="0.5",
        render=_render_markdown("changelog", "changelog"), source="pages/changelog.md",
        title="C-- Changelog – What Is New in Each Version | C Minus Minus",
        description="Release notes for C-- (C Minus Minus): the website, course and handbook, the algorithms "
                    "edition, and versions 0.2.0 and 0.1.0.",
    ),
    Page(
        path="/architecture", tab="features", content="architecture.html", crumb="Architecture", article=True,
        title="C-- Language Architecture & Safety Guarantees | C Minus Minus",
        description="The six invariants behind C--: memory safety, deep-copy value semantics, immutability by default, "
                    "precise diagnostics, and two execution backends.",
    ),
    Page(
        path="/pipeline", tab="pipeline", content="pipeline.html", crumb="Pipeline", article=True,
        title="C-- Compiler Pipeline: Lexer, Parser & Analyzer | C Minus Minus",
        description="How the C-- compiler works: a handwritten lexer, recursive descent Pratt parser, semantic "
                    "analyzer, reference interpreter and ISO C99 transpiler.",
    ),
    Page(
        path="/reference", tab="syntax", content="reference.html", crumb="Reference", article=True,
        title="C-- Language Reference & Syntax Guide | C Minus Minus",
        description="C-- syntax by example: bindings, functions, arrays, lists, stacks, queues, switch and loops. "
                    "Open any snippet in the online playground and run it.",
    ),
    Page(
        path="/about", tab="about", content="about.html", crumb="About", priority="0.6",
        title="About C-- (C Minus Minus) – The Language and Its Authors",
        description="Who makes C-- (C Minus Minus), where the source code lives, and answers to common questions "
                    "about the memory-safe programming language.",
    ),
]

def _handbook_chapter_pages() -> List[Page]:
    import handbook_content
    import handbook_render
    pages = []
    for c in handbook_content.chapters():
        pages.append(Page(
            path=c.path, tab="handbook", content="", crumb=c.title, article=True, priority="0.7",
            render=(lambda c=c: handbook_render.render_chapter(c)), source=f"handbook/{c.number:02d}-{c.slug}.md",
            title=f"{c.title} – The C-- Handbook | C Minus Minus",
            description=f"{c.summary} Chapter {c.number} of the C-- Handbook, with examples you can run.",
        ))
    return pages


PAGES.extend(_handbook_chapter_pages())

PAGES_BY_PATH: Dict[str, Page] = {p.path: p for p in PAGES}

NOT_FOUND = Page(
    path="/404", tab="notfound", content="404.html", crumb="Not found",
    title="Page not found | C-- (C Minus Minus)",
    description="The page you requested does not exist on the C-- (C Minus Minus) website.",
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def absolute(path: str) -> str:
    return SITE_URL + path


def _attr(value: str) -> str:
    return html.escape(value, quote=True)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _mtime_date(path: Path) -> str:
    return _dt.datetime.fromtimestamp(path.stat().st_mtime, _dt.timezone.utc).date().isoformat()


def asset_version(name: str) -> str:
    """Short content hash used to cache-bust web/<name>."""
    return _file_hash(WEB_DIR / name, (WEB_DIR / name).stat().st_mtime_ns)


@lru_cache(maxsize=64)
def _file_hash(path: Path, _mtime: int) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def _json_ld(data: Any) -> str:
    text = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'    <script type="application/ld+json">\n{text}\n    </script>'


def _strip_tags(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


# ---------------------------------------------------------------------------
# Structured data
# ---------------------------------------------------------------------------

def _maker() -> Dict[str, Any]:
    return {
        "@type": "Person",
        "@id": absolute("/#maker"),
        "name": MAKER_NAME,
        "url": MAKER_URL,
        "sameAs": [MAKER_URL, MAKER_GITHUB],
        "description": MAKER_ROLE + ".",
        "knowsAbout": ["Compilers", "Programming language design", "Memory safety", "C", "Python"],
    }


def _persons() -> List[Dict[str, Any]]:
    """The authors, with the maker linked to his full Person entry."""
    return [{"@id": absolute("/#maker")} if name == MAKER_NAME else {"@type": "Person", "name": name}
            for name in AUTHORS]


def _site_graph() -> List[Dict[str, Any]]:
    return [
        {
            "@type": "WebSite",
            "@id": absolute("/#website"),
            "url": absolute("/"),
            "name": SITE_NAME,
            "alternateName": ["C Minus Minus", "Cmm", "C-- programming language"],
            "inLanguage": "en",
            "publisher": {"@id": absolute("/#organization")},
            "creator": {"@id": absolute("/#maker")},
        },
        {
            "@type": "Organization",
            "@id": absolute("/#organization"),
            "name": "C-- (C Minus Minus) Project",
            "url": absolute("/"),
            "logo": absolute("/assets/cmm-icon-512.png"),
            "sameAs": [REPO_URL],
            "founder": {"@id": absolute("/#maker")},
            "member": _persons(),
        },
        _maker(),
    ]


def faq_entries() -> List[Dict[str, str]]:
    """Questions and answers exactly as they appear on the About page."""
    text = _read(CONTENT_DIR / "about.html")
    items = re.findall(r'<h3 class="faq-q">(.*?)</h3>.*?<p class="faq-a">(.*?)</p>', text, re.S)
    return [{"question": _strip_tags(q), "answer": _strip_tags(a)} for q, a in items]


def structured_data(page: Page) -> str:
    graph = _site_graph()
    if page.path == "/":
        graph.append({
            "@type": "SoftwareApplication",
            "@id": absolute("/#software"),
            "name": SITE_NAME,
            "alternateName": "C Minus Minus",
            "description": page.description,
            "url": absolute("/"),
            "applicationCategory": "DeveloperApplication",
            "applicationSubCategory": "Programming language",
            "operatingSystem": "Windows, macOS, Linux",
            "softwareVersion": SOFTWARE_VERSION,
            "license": "https://opensource.org/licenses/MIT",
            "downloadUrl": REPO_URL,
            "codeRepository": REPO_URL,
            "programmingLanguage": "Python",
            "image": absolute(OG_IMAGE_PATH),
            "author": _persons(),
            "creator": {"@id": absolute("/#maker")},
            "maintainer": {"@id": absolute("/#maker")},
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        })
    if page.article:
        graph.append({
            "@type": "TechArticle",
            "headline": page.title.split(" | ")[0],
            "description": page.description,
            "url": absolute(page.path),
            "mainEntityOfPage": absolute(page.path),
            "image": absolute(OG_IMAGE_PATH),
            "author": _persons(),
            "publisher": {"@id": absolute("/#organization")},
            "datePublished": DATE_PUBLISHED,
            "dateModified": page.modified(),
            "inLanguage": "en",
        })
    if page.path == "/about":
        graph.append({
            "@type": "AboutPage",
            "url": absolute("/about"),
            "name": page.title,
            "about": {"@id": absolute("/#software")},
            "mainEntity": {"@id": absolute("/#maker")},
        })
        graph.append({
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": e["question"],
                 "acceptedAnswer": {"@type": "Answer", "text": e["answer"]}}
                for e in faq_entries()
            ],
        })
    if page.tab == "learn":
        graph.extend(_course_graph(page))
    if page.path == "/handbook":
        import handbook_content
        graph.append({
            "@type": "Book",
            "@id": absolute("/handbook#book"),
            "name": "The C-- Handbook",
            "url": absolute("/handbook"),
            "description": page.description,
            "author": _persons(),
            "inLanguage": "en",
            "bookFormat": "https://schema.org/EBook",
            "isAccessibleForFree": True,
            "encoding": {"@type": "MediaObject", "contentUrl": absolute(HANDBOOK_PDF_PATH),
                         "encodingFormat": "application/pdf"},
            "hasPart": [{"@type": "Chapter", "position": c.number, "name": c.title, "url": absolute(c.path)}
                        for c in handbook_content.chapters()],
        })
    if page.path != "/" and page.path in PAGES_BY_PATH:
        crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": absolute("/")}]
        if page.path.startswith("/handbook/"):
            crumbs.append({"@type": "ListItem", "position": 2, "name": "Handbook", "item": absolute("/handbook")})
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": page.crumb, "item": absolute(page.path)})
        graph.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    return _json_ld({"@context": "https://schema.org", "@graph": graph})


# ---------------------------------------------------------------------------
# The course (/learn)
# ---------------------------------------------------------------------------

def _course_graph(page: Page) -> List[Dict[str, Any]]:
    import course_content as cc  # local import: the course module imports the compiler

    course = {
        "@type": "Course",
        "@id": absolute("/learn#course"),
        "name": "Learn C-- (C Minus Minus)",
        "description": LEARN_PAGE.description,
        "url": absolute("/learn"),
        "provider": {"@id": absolute("/#organization")},
        "inLanguage": "en",
        "isAccessibleForFree": True,
        "educationalLevel": "Beginner to intermediate",
        "teaches": ["C-- programming", "Algorithms", "Data structures"],
        "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "online", "courseWorkload": "PT6H"},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD", "category": "Free"},
    }
    crumbs = [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": absolute("/")},
        {"@type": "ListItem", "position": 2, "name": "Learn", "item": absolute("/learn")},
    ]
    if page.path == "/learn":
        course["hasPart"] = [
            {"@type": "LearningResource", "name": lesson.title, "url": absolute(f"/learn/{t.slug}/{lesson.slug}")}
            for t, _, _, lesson in cc.all_lessons()
        ]
        return [course, {"@type": "BreadcrumbList", "itemListElement": crumbs}]
    crumbs.append({"@type": "ListItem", "position": 3, "name": page.crumb, "item": absolute(page.path)})
    return [
        {
            "@type": "LearningResource",
            "name": page.crumb,
            "description": page.description,
            "url": absolute(page.path),
            "learningResourceType": "Lesson",
            "isPartOf": {"@id": absolute("/learn#course")},
            "inLanguage": "en",
            "isAccessibleForFree": True,
        },
        {"@type": "BreadcrumbList", "itemListElement": crumbs},
    ]


LEARN_PAGE = Page(
    path="/learn", tab="learn", content="", crumb="Learn", priority="0.9",
    title="Learn C-- – Free Interactive Course with Graded Problems | C Minus Minus",
    description="A free, interactive C-- course in two tracks: programming foundations, then algorithms and data "
                "structures. Run examples in place and solve problems graded by the real interpreter.",
)


def lesson_page(track, lesson) -> Page:
    return Page(
        path=f"/learn/{track.slug}/{lesson.slug}", tab="learn", content="", crumb=lesson.title, priority="0.7",
        title=f"{lesson.title} – {track.title} | Learn C--",
        description=f"{lesson.summary} An interactive C-- lesson with runnable examples and graded problems.",
    )


# ---------------------------------------------------------------------------
# HTML rendering
# ---------------------------------------------------------------------------

def _head(page: Page, indexable: bool) -> str:
    title = _attr(page.title)
    desc = _attr(page.description)
    url = _attr(absolute(page.path))
    image = _attr(absolute(OG_IMAGE_PATH))
    robots = "index, follow, max-image-preview:large, max-snippet:-1" if indexable else "noindex, follow"
    lines = [
        f"    <title>{title}</title>",
        f'    <meta name="description" content="{desc}">',
        f'    <meta name="robots" content="{robots}">',
        f'    <meta name="author" content="{_attr(MAKER_NAME)}">',
    ]
    if indexable:
        lines.append(f'    <link rel="canonical" href="{url}">')
    lines += [
        '    <meta property="og:type" content="website">',
        f'    <meta property="og:site_name" content="{_attr(SITE_NAME)}">',
        f'    <meta property="og:title" content="{title}">',
        f'    <meta property="og:description" content="{desc}">',
        f'    <meta property="og:url" content="{url}">',
        f'    <meta property="og:image" content="{image}">',
        f'    <meta property="og:image:width" content="{OG_IMAGE_SIZE[0]}">',
        f'    <meta property="og:image:height" content="{OG_IMAGE_SIZE[1]}">',
        '    <meta property="og:image:alt" content="C-- (C Minus Minus): memory safety by removal, not by runtime.">',
        '    <meta property="og:locale" content="en_US">',
        '    <meta name="twitter:card" content="summary_large_image">',
        f'    <meta name="twitter:title" content="{title}">',
        f'    <meta name="twitter:description" content="{desc}">',
        f'    <meta name="twitter:image" content="{image}">',
    ]
    google = os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip()
    bing = os.environ.get("BING_SITE_VERIFICATION", "").strip()
    if google:
        lines.append(f'    <meta name="google-site-verification" content="{_attr(google)}">')
    if bing:
        lines.append(f'    <meta name="msvalidate.01" content="{_attr(bing)}">')
    return "\n".join(lines)


def _mark_active_nav(document: str, tab: str) -> str:
    path = _path_for_tab(tab)
    if not path:
        return document
    old = f'<a class="nav-tab" href="{path}" data-tab="{tab}" id="tab-btn-{tab}">'
    new = f'<a class="nav-tab active" href="{path}" data-tab="{tab}" id="tab-btn-{tab}" aria-current="page">'
    document = document.replace(old, new, 1)
    menu = document.find('class="nav-menu-panel"')
    if menu != -1:
        link = f'<a href="{path}">'
        at = document.find(link, menu)
        if at != -1:
            document = document[:at] + f'<a href="{path}" aria-current="page">' + document[at + len(link):]
    return document


def _with_site_footer(section_html: str) -> str:
    """Content pages end with the product footer; app screens (playground, lessons) do not."""
    if "lesson-view" in section_html:
        return section_html
    footer = _read(TEMPLATE_DIR / "site_footer.html").replace("{{@HANDBOOK_PDF}}", HANDBOOK_PDF_PATH)
    body = section_html.rstrip()
    end = body.rfind("</section>")
    return body[:end] + footer + body[end:] + "\n"


def _path_for_tab(tab: str) -> str:
    if tab == "learn":
        return "/learn"
    for p in PAGES:
        if p.tab == tab:
            return p.path
    return ""


def _activate(section_html: str) -> str:
    return re.sub(r'class="tab-view(?=[ "])', 'class="tab-view active', section_html, count=1)


def render_page(page: Page, indexable: bool = True, section_html: Optional[str] = None) -> str:
    """Render a page. Course pages pass their own section markup in section_html."""
    layout = _read(TEMPLATE_DIR / "layout.html")
    playground = _read(CONTENT_DIR / "playground.html")
    is_playground = page.tab == "playground"
    playground = playground.replace("{{@PLAYGROUND_HEADING}}", "h1" if is_playground else "h2")

    sections = [_activate(playground) if is_playground else playground]
    if not is_playground:
        if section_html is None:
            section_html = page.render() if page.render is not None else _read(CONTENT_DIR / page.content)
        sections.append(_with_site_footer(_activate(section_html)))

    out = layout.replace("{{@HEAD}}", _head(page, indexable))
    out = out.replace("{{@JSONLD}}", structured_data(page) if indexable else "")
    out = out.replace("{{@SECTIONS}}", "\n".join(s.rstrip("\n") for s in sections))
    if page.tab in ("learn", "handbook", "install"):
        # learn.js runs the in-page examples (course, handbook, get started)
        out = out.replace("</head>", f'    <script src="/learn.js?v={asset_version("learn.js")}" defer></script>\n</head>', 1)
    for name in ("style.css", "runtime.js", "app.js"):
        out = out.replace(f"{{{{@ASSET:{name}}}}}", f"/{name}?v={asset_version(name)}")
    return _keep_cmm_whole(_mark_active_nav(out, page.tab))


_KEEP_WHOLE_RE = re.compile(r'<(h[1-3]|p class="(?:home-lead|doc-lead|hb-summary|home-sub)")\b[^>]*>.*?</(?:h[1-3]|p)>', re.S)


def _keep_cmm_whole(document: str) -> str:
    """Wrap "C--" in headings and lead paragraphs so a line never breaks between its hyphens."""
    def fix_block(m: "re.Match[str]") -> str:
        return re.sub(r">([^<]*)<", lambda t: ">" + t.group(1).replace("C--", '<span class="nw">C--</span>') + "<", m.group(0))
    head, sep, body = document.partition("<body>")
    return head + sep + _KEEP_WHOLE_RE.sub(fix_block, body) if sep else document


def inline_script_hashes(document: str) -> List[str]:
    """CSP hashes for executable inline <script> blocks in a rendered page."""
    hashes = []
    for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", document, re.S):
        if "src=" in attrs or "application/ld+json" in attrs:
            continue
        digest = hashlib.sha256(body.encode("utf-8")).digest()
        hashes.append("'sha256-" + base64.b64encode(digest).decode("ascii") + "'")
    return hashes


# ---------------------------------------------------------------------------
# Crawl infrastructure
# ---------------------------------------------------------------------------

AI_CRAWLERS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
    "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot",
    "Bingbot", "DuckAssistBot", "Meta-ExternalAgent", "MistralAI-User", "cohere-ai",
]


def robots_txt() -> str:
    ai = "".join(f"User-agent: {bot}\n" for bot in AI_CRAWLERS)
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n"
        "\n"
        "# Search engines and AI assistants are welcome to read and cite this site.\n"
        "# A plain-text summary for language models is at /llms.txt.\n"
        f"{ai}"
        "Allow: /\n"
        "Disallow: /api/\n"
        "\n"
        f"Sitemap: {absolute('/sitemap.xml')}\n"
    )


def _page_text(page: Page) -> str:
    """Readable plain text of a content fragment, one paragraph per line."""
    text = page.render() if page.render is not None else _read(CONTENT_DIR / page.content)
    text = re.sub(r"<(script|style|svg|textarea)\b.*?</\1>", " ", text, flags=re.S)
    text = re.sub(r"</(p|h[1-6]|li|div|summary|details|tr|pre|section|article)>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    lines = (re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def llms_txt() -> str:
    """A curated map of the site for AI assistants (llmstxt.org format)."""
    import course_content as cc
    home = PAGES_BY_PATH["/"]
    docs = "".join(
        f"- [{p.title.split(' | ')[0]}]({absolute(p.path)}): {p.description}\n"
        for p in PAGES if p.path != "/"
    )
    tracks = "".join(
        f"- [{t.title}]({absolute('/learn#' + t.slug)}): "
        + ", ".join(lesson.title for lesson in t.lessons()) + "\n"
        for t in cc.TRACKS
    )
    return (
        f"# {SITE_NAME}\n\n"
        f"> {home.description}\n\n"
        "C-- (C Minus Minus) is a teaching systems programming language and compiler. It keeps C's explicit "
        "style but removes raw pointers, null, pointer arithmetic and uninitialized variables, so the memory bugs "
        "that need them cannot be written. Programs run in a reference interpreter or are transpiled to ISO C99. "
        "This C-- is unrelated to the intermediate language of the same name used by the Glasgow Haskell Compiler.\n\n"
        f"- Website: {absolute('/')}\n"
        f"- Source code: {REPO_URL} (MIT license)\n"
        f"- Made by: {MAKER_NAME} ({MAKER_URL}, {MAKER_GITHUB}), with {' and '.join(a for a in AUTHORS if a != MAKER_NAME)}\n"
        f"- Current version: {SOFTWARE_VERSION}\n\n"
        "## Docs\n\n"
        f"{docs}\n"
        "## Learn C--\n\n"
        f"- [Interactive course]({absolute('/learn')}): {LEARN_PAGE.description}\n"
        f"{tracks}\n"
        "## Maker\n\n"
        f"- [{MAKER_NAME}]({MAKER_URL}): {MAKER_ROLE}.\n"
        f"- [GitHub profile]({MAKER_GITHUB})\n\n"
        "## Optional\n\n"
        f"- [Full text of the site]({absolute('/llms-full.txt')}): every page as plain text\n"
        f"- [The C-- Handbook (PDF)]({absolute(HANDBOOK_PDF_PATH)}): the whole language explained simply, in one file\n"
    )


def llms_full_txt() -> str:
    """Every public page as plain text, for assistants that read one file."""
    import course_content as cc
    parts = [llms_txt()]
    for page in PAGES:
        parts.append(f"\n---\n\n# {page.title}\n\nURL: {absolute(page.path)}\n\n{_page_text(page)}\n")
    lessons = "".join(
        f"- {track.title}: {lesson.title} ({absolute(f'/learn/{track.slug}/{lesson.slug}')})\n"
        for track, _, _, lesson in cc.all_lessons()
    )
    parts.append(f"\n---\n\n# {LEARN_PAGE.title}\n\nURL: {absolute('/learn')}\n\n"
                 f"{LEARN_PAGE.description}\n\nLessons:\n{lessons}")
    return "".join(parts)


def humans_txt() -> str:
    others = "".join(f"\n    Author: {name}" for name in AUTHORS if name != MAKER_NAME)
    return (
        "/* TEAM */\n"
        f"    Maker and maintainer: {MAKER_NAME}\n"
        f"    Site: {MAKER_URL}\n"
        f"    GitHub: {MAKER_GITHUB}\n"
        f"{others.lstrip(chr(10))}\n\n"
        "/* SITE */\n"
        f"    Website: {absolute('/')}\n"
        f"    Source: {REPO_URL}\n"
        "    Language: English\n"
        "    Built with: Python, C99, Pyodide, Cloudflare\n"
    )


def indexnow_key_file(path: str) -> Optional[str]:
    return INDEXNOW_KEY if path == f"/{INDEXNOW_KEY}.txt" else None


def sitemap_xml(repo_root: Path) -> str:
    entries = []
    for page in PAGES:
        entries.append((absolute(page.path), page.modified(), page.priority))
    import course_content as cc
    course_date = _mtime_date(WEB_DIR / "course_content.py")
    entries.append((absolute("/learn"), course_date, LEARN_PAGE.priority))
    for track, _, _, lesson in cc.all_lessons():
        entries.append((absolute(f"/learn/{track.slug}/{lesson.slug}"), course_date, "0.7"))
    pdf = repo_root / HANDBOOK_PDF_PATH.lstrip("/")
    if pdf.is_file():
        entries.append((absolute(HANDBOOK_PDF_PATH), _mtime_date(pdf), "0.5"))
    urls = "".join(
        f"  <url>\n    <loc>{html.escape(loc)}</loc>\n    <lastmod>{lastmod}</lastmod>\n"
        f"    <priority>{priority}</priority>\n  </url>\n"
        for loc, lastmod, priority in entries
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}</urlset>\n"
    )


def web_manifest() -> str:
    return json.dumps({
        "name": SITE_NAME,
        "short_name": "C--",
        "description": PAGES_BY_PATH["/"].description,
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#09090b",
        "theme_color": "#09090b",
        "icons": [
            {"src": "/assets/cmm-icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/assets/cmm-icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/assets/cmm-icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }, indent=2)


def google_verification_file(path: str) -> Optional[str]:
    """Body for an HTML-file Search Console verification, if configured."""
    name = os.environ.get("GOOGLE_SITE_VERIFICATION_FILE", "").strip().lstrip("/")
    if name and re.fullmatch(r"google[0-9a-f]+\.html", name) and path == "/" + name:
        return f"google-site-verification: {name}"
    return None
