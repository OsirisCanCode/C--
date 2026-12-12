# Changelog
All notable changes to the C-- programming language and compiler are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] - v0.3 "Algorithms Edition"

Target use case: C-- as the safe language for algorithms and data structures (learning DSA, interviews, auto-graded judges). Analysis and full requirements: `docs/LANGUAGE_GAP_ANALYSIS.md`.

### Added
- `break` and `continue` in all loops (a `break` inside `switch` leaves the enclosing loop).
- For-each loops `for (x in c)` over arrays, lists, sets, map keys and strings (iterating a snapshot).
- Module-level constants: `const NAME = expr;` (initializers may not call functions).
- Structs: `struct Name { field: type, ... }`, literals `Name { field: value }`, field access and field assignment, with value semantics.
- Nested collections (`array<array<int>>`, `map<string, list<int>>`, ...) and nested assignment targets (`grid[i][j] = v`, `p.x += 1`, `people[0].age = 3`).
- `map<K, V>` and `set<T>` with insertion-ordered iteration.
- Methods on nested places (`adj[u].push(v)`) and non-mutating methods on computed values (`input().trim().words()`).
- String concatenation (`+`, `+=`), lexicographic ordering, and string methods `contains`, `find`, `starts_with`, `ends_with`, `substring`, `upper`, `lower`, `trim`, `split`, `words`, `replace`.
- Built-ins `str`, `to_int`, `to_float`, `ord`, `chr`, `abs`, `min`, `max`, `sqrt`, `pow`, `floor`, `ceil`, `join`.
- `sort`, `reverse`, `index_of` (and `contains` on arrays).
- Diagnostics E032-E046 and R015-R016 with plain-language explanations and golden tests.
- C backend: support for the whole language. That covers strings (concatenation, ordering, indexing, every method, `str()`), arrays, lists, stacks and queues (nested too), insertion-ordered `map`/`set` with int/string/bool keys, structs with value semantics, `for (x in ...)`, `switch`, `break`/`continue`, constants (folded where possible) and every built-in. Generated code includes a self-contained, reference-counted, copy-on-write runtime that only emits the parts a program uses. Native binaries match `cmm run` byte for byte, including runtime diagnostics with explanations and exit codes, and compile with `-std=c99 -Wall -Wextra -pedantic -Werror`.
- `tests/test_codegen_c.py` checks native/interpreter parity for every example, the algorithm suite, six backend stress programs and 48 runtime-error programs (`tests/c_backend/`).
- Seven algorithm example programs in `examples/algorithms/` and two new playground examples.

### Fixed
- Subprocess-based tests (including all golden diagnostics) ran whatever `cmm` was installed instead of this checkout; `tests/conftest.py` now pins them.
- Golden tests `R008`, `E010`, `E001` and `E002` did not trigger their named codes; they do now, and a guard test enforces it for every golden file.
- `while (true) { return x; }` no longer reports E013.
- Generated C no longer triggers clang's `-Wparentheses-equality` warning.
- README/CHANGELOG no longer claim a `read_line()` builtin, first-class functions, string slicing or switch exhaustiveness checks.

### Changed
- T001 can no longer be triggered by a valid program. It remains as an internal guard, its explanation now says so, and its golden test was removed.
- Transpiled programs must be linked with `-lm` on Linux (for `sqrt`, `pow`, `floor`, `ceil`).

### Changed (breaking)
- `break continue in const struct map set` are now keywords.
- `string + string` and string ordering are now valid (previously E006).
- The new built-in names cannot be used for user functions (E010).

## [0.2.0] - 2026-10-20

### Added
- **Beginner-Friendly Error Explanations & Fix Guidance**:
  - Unified diagnostic renderer with line-numbered source gutters, token underlines, and caret alignment.
  - Plain-language explanations ("what went wrong") free from compiler jargon across all 60 active diagnostic codes.
  - Concrete, actionable guidance ("how to fix") with sample code patterns and values.
  - Typo and fuzzy identifier suggestions ("did you mean '...'?") powered by a deterministic Damerau-Levenshtein distance algorithm.
  - Automatic 76-column word wrapping with 6-space indented code samples.
  - `--no-help` CLI flag to suppress extended help blocks and restore the concise 3-line format.
  - Automated diagnostic reference documentation generated at `docs/errors.md`.
  - Comprehensive test suite in `tests/test_error_help.py` and 59 golden error tests in `tests/errors/`.

- **C-- v0.2 Language Features**:
  - Functions: First-class named functions, typed parameters, explicit return types (`fn name(a: int) -> int { ... }`), and recursion limit safeguards.
  - Collections: Fixed-size arrays (`array<T>(size, fill)`), dynamic lists (`list<T>()`), LIFO stacks (`stack<T>()`), FIFO queues (`queue<T>()`).
  - Standard Library I/O: Interactive console input (`read_line()`), numeric parsing (`parse_int()`, `parse_float()`).
  - Control Flow: Multi-branch `switch` statement with exact type matching and exhaustiveness checks.
  - String Slicing: Native indexing into string literals.
  - String Operations: `len()` method on strings.
  - Deep-copy value semantics on variable assignment and parameter passing for all collections.

### Changed
- CLI default diagnostic output upgraded to friendly gutter format with extended explanations.
- Standardized error details dictionary across lexer, parser, analyzer, and interpreter.

## [0.1.0] - 2026-10-19

### Added
- Initial specification and reference implementation for C-- v0.1.0.
- Lexer, recursive-descent parser, semantic analyzer, and tree-walking interpreter.
- ANSI C99 transpilation pipeline via `cmm transpile`.
- Standard arithmetic, comparisons, logical expressions, and variable bindings (`let` vs `mut`).
- While loops, do-while loops, for loops, if-else conditionals.
- Comprehensive golden test suite and CLI test coverage.
