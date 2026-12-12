# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Two groups of learners, served by two tracks that share one course:

- **Beginners:** people writing their first programs. They need variables, types, control flow and functions explained from zero, with nothing assumed.
- **DSA learners:** students who know a little programming and want to learn algorithms and data structures. That means interview and exam prep and auto-graded judge problems, in a language that stops them with a clear message instead of corrupting memory.

The beginner track feeds into the DSA track. A learner who already knows the basics can start at DSA.

Secondary audiences already served by the site: evaluators of the compiler project (faculty, reviewers) and developers curious about the language design.

## Product Purpose

C-- is a statically typed, memory-safe imperative language with C's explicit style. Raw pointers, null, pointer arithmetic and uninitialized variables are removed at the grammar level. The website lets people try the language (playground), understand it (reference, architecture, pipeline), and learn it (the course).

The course succeeds when a learner goes from no C-- to writing correct algorithm programs: BFS, Dijkstra, DP, topological sort, structs and maps. Each step is checked by the real interpreter in the browser.

## Positioning

The safe language for algorithms and data structures. Every mistake a learner makes produces a precise diagnostic with "what went wrong / how to fix" and an example. That covers 60+ static codes and 16 runtime codes, so the compiler itself acts as the tutor. Value semantics mean two names never alias the same data, which removes a whole class of confusion beginners hit in C, Java and Python. The same program runs in the interpreter or as native C99 with identical output.

## Operating Context

- **Where learning happens:** in the browser, on the site served by `web/server.py`, a zero-dependency Python `http.server`. Code runs through `/api/run`, `/api/check`, `/api/transpile`, `/api/ast` and `/api/tokens`, backed by the real lexer, parser, analyzer and interpreter.
- **The learning loop:** read a short explanation, edit code, run it, and get output or a diagnostic. An exercise is checked by comparing the program's stdout with the expected output; some exercises supply stdin.
- **Progress:** kept in the browser (localStorage). There are no accounts and no server-side storage, and progress does not move between devices.
- **Local use:** learners can also install locally (`python3 -m cmm run file.cmm`) and transpile to C99.

## Capabilities and Constraints

- **Language (v0.3 "Algorithms Edition"):** `let`/`mut` and the types int, float, bool and string. Control flow covers if, while, do-while, for, `for (x in c)`, switch, break and continue. Functions, `const` and structs with value semantics. Collections are array, list, stack, queue, map and set, nested as needed. Built-ins: str, to_int, to_float, ord, chr, abs, min, max, sqrt, pow, floor, ceil, join, input, parse_int and parse_float.
- **Interpreter:** has `--max-steps` (R005) and a call-depth limit (R007). The C99 backend supports the whole language.
- **Site:** server-rendered HTML pages from `web/content/*.html` in `web/templates/layout.html`, with one shared `web/style.css` and `web/app.js`. Fonts are self-hosted (Inter, JetBrains Mono). Dark and light themes. The Content Security Policy is set by the server.
- **No third-party runtime dependencies** in the server or the site.
- **Version shown on the site:** v0.2.0. Bumping it is the maintainers' decision.

## Brand Commitments

- Name: "C--" (C Minus Minus). Guiding principle: "Safety by Removal".
- Compiler Design Capstone at SCOPE (School of Computer Science & Engineering), Center for AI Research. Team: Ronit Mexson, Mit Kumar Raju Panchal and Garv Gupta. Faculty advisor: Prof. Hariharan R L.
- Not related to GHC's C-- intermediate language. The site says so.

## Evidence on Hand

- Real programs with pinned outputs: `examples/*.cmm`, plus seven algorithm programs in `examples/algorithms/` (BFS, Dijkstra, knapsack, topo sort, brackets, word frequency, struct ranking).
- Real diagnostics and their explanations: `cmm/explanations.py`, `docs/errors.md`.
- `LANGUAGE_GUIDE.md`, `README.md`, `docs/LANGUAGE_GAP_ANALYSIS.md`, and the specification PDF under `/document/`.
- **Absent:** learner testimonials, enrolment numbers, completion statistics, certificates, endorsements. Do not fabricate them.

## Product Principles

1. **The compiler is the teacher.** Lessons lean on real diagnostics. A learner's mistake is a teaching moment the tool explains, not a failure screen.
2. **Run everything.** Every concept is shown in code the learner can run and change. Nothing is screenshot-only.
3. **Earn each step.** Exercises are checked by real output, not multiple-choice guessing, and progress is honest.
4. **No accounts, no friction.** Learning starts on the first click and nothing is collected.
5. **Truthful about the language.** Lessons teach what C-- actually does today, including its limits.

## Accessibility & Inclusion

- Works with the keyboard alone, including the code editor and running exercises.
- Respects `prefers-reduced-motion` and both color schemes.
- Readable for non-native English speakers: plain sentences, no idioms in lessons.
