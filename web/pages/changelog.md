title: Changelog
summary: What changed in each version of C--.
---

## December 2026: website, course and handbook

- A new home for C-- at cmm.ronitmesxon.xyz. The compiler now runs entirely in your browser, so the playground and the course need no server and no install.
- A free [course](/learn): 20 short lessons in two tracks, from your first program to graphs and dynamic programming, with 28 problems checked by the real compiler.
- [The C-- Handbook](/handbook): the whole language explained in plain words, on the web and as a PDF.
- New [Get started](/install) and [Examples](/examples) pages.

## Algorithms edition (available on this site)

The tools you need for real algorithm problems.

- `break` and `continue` in every loop.
- `for (item in collection)` loops over arrays, lists, sets, map keys and the letters of a string.
- Constants with `const`.
- Structs: records with named fields, copied like every other value.
- Maps and sets, and collections inside collections, such as a grid of numbers.
- Text tools: joining strings with `+`, and `contains`, `find`, `split`, `words`, `replace`, `trim`, `upper`, `lower` and more.
- Maths and conversion functions: `abs`, `min`, `max`, `pow`, `sqrt`, `floor`, `ceil`, `str`, `to_int`, `to_float`, `ord`, `chr` and `join`.
- `sort`, `reverse` and `index_of` on arrays and lists.
- The C compiler now supports the whole language, and programs built from C behave exactly like `cmm run`, including the error messages.

## Version 0.2.0: 20 October 2026

- Friendly error messages: every error says what went wrong and how to fix it, and suggests the name you probably meant when you mistype one.
- Functions with typed inputs and a return type, including recursion with a safe depth limit.
- Arrays, lists, stacks and queues. Assigning or passing a collection copies it, so two names never share data by accident.
- Reading input with `input()`, and turning text into numbers with `parse_int` and `parse_float`.
- `switch` for choosing between many values.
- The length of a string with `.len()`, and its characters by position.

## Version 0.1.0: 19 October 2026

- The first release of C--: the compiler, the interpreter and the C translator.
- Read-only `let` and changeable `mut` values, numbers, text, true/false values and arithmetic with overflow checks.
- `if`/`else`, `while`, `do`-`while` and `for` loops.
