---
version: 1
slug: "web-content-home-html"
primary_target: "web/content/home.html"
related_targets: ["web/templates/layout.html","web/style.css"]
---

# Home (/) — Persuade

Scope: the public home page of C--, the first thing a developer or learner sees from search, LinkedIn or a shared link. Visitor mode: Persuade.
Audience: developers curious about a memory-safe C-like language; beginners and DSA learners deciding whether to learn it.
Job: understand in seconds what C-- removes and why that makes it safe, then start (Get started / Learn / Playground).
Proof on hand: real compiler behaviour (diagnostics, C99 output, the course grader), 800+ tests, 60 diagnostic codes, 2 backends, runs in the browser.
Constraints: product, not a school project: no institution, advisor, IDs or "capstone"; authors credited by name only. Keep the established dark world, Inter + JetBrains Mono, one signal blue. Readable without JavaScript. Every number shown must be true.

## Direction contract

THESIS: C-- is defined by what it deletes. The page demonstrates removal: real C next to real C--, with the dangerous constructs struck through, rather than a generic hero-plus-feature-cards page.

OWN-WORLD: Zinc ground, hairline-ruled panels, code wells in JetBrains Mono without ligatures. A strike is a 2px err-red rule through the exact C tokens that cause the bug (Meaning-Only: red marks a fault); the C-- side shows the replacement in ordinary syntax colours with a one-line plain-English note. Signal blue only on links and the primary action.

STORY: The visitor sees C's familiar shape, sees the parts that cause crashes struck out, reads that C-- simply has no such construct, then sees proof it is a working product (course, playground, C99 output, numbers) and picks a path: Get started, Learn, Handbook.

FIRST VIEWPORT: Left 5/12: kicker-free headline "Keep C's style. Delete its crash bugs." at display scale, one-sentence lead, primary "Get started" + secondary "Learn C--". Right 7/12: a paired C / C-- code panel at full readable size, C on top with null deref and unchecked index struck, C-- below compiling clean; a row of three removal tags (no null, no pointer math, no unchecked index) under it.

FORM: "Safety by removal" (my ranked list #2, dealt by the roll), seed:2009709952bb32e2. Signature interaction: tabs on the removal panel switch between three removals (null, out-of-bounds, overflow), each showing C struck through and the C-- answer with its real runtime/compile message; without JS all three render stacked. Motion grammar: the strike draws left to right once when a removal is shown (reduced motion: drawn).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
