# C-- Gap Analysis, Use Case and Requirements

**Date:** 2026-12-12 · **Scope:** the whole repository (compiler, interpreter, C99 backend, web playground, VS Code extension, docs, tests) · **Result:** v0.3 "Algorithms Edition" additions, listed in §5

This document answers three questions:

1. What makes C-- feel incomplete today?
2. What should C-- be *for* (the way JavaScript is for the web)?
3. What does the language need to be complete for that job, and what works now?

---

## 1. What C-- already does well

The v0.2 core is solid and carefully built:

| Strength | Where it lives |
|---|---|
| Static types with no implicit conversions except `int → float` widening | `cmm/types.py`, `cmm/analyzer.py` |
| No null, no pointers, no undefined behaviour; checked 64-bit overflow, division by zero and index bounds | `cmm/interpreter.py`, `cmm/runtime_values.py` |
| Immutable by default (`let` / `mut`), mandatory initialisation | analyzer E002/E003 |
| Value semantics: collections are deep-copied, so aliasing bugs are impossible | `copy_value` |
| Bounded execution: step limit (`--max-steps`), call depth (1000), collection size (10M) | R005, R007, R013 |
| Plain-language diagnostics with fix suggestions and "did you mean" | `cmm/explanations.py`, `cmm/diagnostic_render.py` |
| Zero dependencies; runs anywhere Python 3.10+ runs | `pyproject.toml` |
| A C99 backend that compiles the whole language to native code (about 47× faster here on a 3M-element sieve) | `cmm/codegen_c.py` |
| Web playground with live checking, AST/token views and C output | `web/` |

Before any changes, all 445 tests passed, every example's C output matched the interpreter, and all 7 playground examples ran.

---

## 2. Why it felt incomplete

I tried to write ordinary programs and kept hitting walls. Each item below was tested against the v0.2 code and failed:

| Missing | Why it hurts | Example that failed |
|---|---|---|
| `break` / `continue` | Every search loop needs an early exit; programmers end up with flag variables | `while (true) { ... break; }` → *'break' is reserved* |
| String concatenation, `str()` | Output like `"total: " + str(n)` was impossible; only one value per `print` | `"a" + "b"` → E006 |
| String comparison | Strings could not be sorted or ordered | `"a" < "b"` → E006 |
| String methods | No way to parse input lines: no `split`, `trim`, `find`, `substring`, `upper`... | `s.split(" ")` → E026 |
| Nested collections | No 2-D grids, no adjacency lists, so no dynamic programming and no graphs | `array<array<int>>` → syntax error |
| Hash maps and sets | No counting, memoisation, visited sets or lookup tables | `map<string, int>` → syntax error |
| Structs | Related values had to live in parallel arrays | `struct` → reserved |
| `for (x in ...)` loops | Every iteration needed manual index bookkeeping | `in` → reserved |
| Constants | No shared `MOD = 1000000007` or `INF`; only locals existed | top-level `let` → S001 |
| Math library | No `abs`, `min`, `max`, `sqrt`, `pow`, `floor`, `ceil` | `sqrt(16.0)` → E008 |
| Conversions | No `float → int` or `int → string` | `int(3.7)` → syntax error |
| Sorting / reversing | Every program had to hand-write a sort | `l.sort()` → E026 |
| Method chaining on values | `input().trim()` and `"a b".words()` were rejected (methods only on variables) | syntax error at `.` |

With these gaps, C-- could express textbook exercises such as factorial or FizzBuzz, but not the next step up: word counts, graph search, DP tables, or parsing a line of input.

### Defects found during verification

These were bugs in the existing project, independent of new features:

| Defect | Impact | Fixed |
|---|---|---|
| Golden error tests ran **another copy of C--**. `python -m cmm` from `tests/errors` imported an older `cmm-lang 0.1.0` installed from a different folder | The diagnostic golden tests were not testing this repository at all | ✅ `tests/conftest.py` pins subprocesses to this repo |
| 4 golden tests did not trigger the code they are named after: `R008_eof_read` (actually E008, calls a non-existent `read_line`), `E010_redefine_builtin` (actually a syntax error), `E001_type_mismatch` (syntax error), `E002_immutable_assign` (actually E003) | R008, E010, E001 and E002 were effectively untested | ✅ Fixed, plus a new guard test that checks every golden file triggers its named code |
| Generated C had `if (((a) == (b)))`, which clang flags with `-Wparentheses-equality` when the left side is a plain variable | Contradicted the "warning-free C99" claim | ✅ Conditions are now parenthesised once |
| README/CHANGELOG claim a `read_line()` builtin, "first-class functions", "string slicing" and "switch exhaustiveness checks" | None of these exist (the builtin is `input()`) | ✅ Corrected |
| `while (true) { return x; }` reported "does not return a value on all paths" (E013) | False positive on a common pattern | ✅ Infinite loops without `break` now count as returning |

---

## 3. The use case: C-- is the safe language for algorithms and data structures

> JavaScript is for the web, SQL for databases, Python for data science.
> **C-- is for algorithmic problem solving where safety, determinism and sandboxing matter:** learning data structures and algorithms, coding interviews and exams, and auto-graded online judges.

### Why this fits what C-- already is

| What the domain needs | What C-- already had |
|---|---|
| Judges run **untrusted student code** | No file, network or system access; memory-safe; step, depth and size limits |
| **Reproducible results** for grading | Deterministic integer division, checked overflow, IEEE floats, insertion-ordered maps and sets |
| Beginners need to understand **why** their code is wrong | Plain-language diagnostics with fixes and suggestions |
| No "works on my machine" undefined behaviour (the C/C++ curse in contests) | No UB by construction; every fault is a clear runtime error with a line number |
| Speed for large inputs (Python's weakness) | C99 backend producing native code |
| Familiar syntax for C/Java learners | C-style braces, `for`, `while`, `switch` |
| Browser-based practice | Web playground with live checking |

### Who uses it, and for what

* **Students** learning stacks, queues, BFS/DFS, DP and hashing, who get errors that teach rather than segfaults.
* **Instructors and online judges** who need a sandboxed, deterministic language with readable feedback.
* **Interview practice** with C-like syntax and Python-like safety.

---

## 4. Requirements for a complete algorithms language

Status: ✅ implemented and tested in this change · ⏳ still to do. Priority: **P0** blocks typical problems · **P1** strongly expected · **P2** nice to have.

### 4.1 Language core

| # | Requirement | Pri | Status |
|---|---|---|---|
| L1 | `break` / `continue` in all loops | P0 | ✅ |
| L2 | `for (x in collection)` over arrays, lists, sets, map keys and strings | P0 | ✅ |
| L3 | Module-level `const` | P0 | ✅ |
| L4 | `struct` types with literals, field access and field assignment | P0 | ✅ |
| L5 | Nested assignment targets: `grid[i][j] = v`, `p.x += 1`, `people[0].age = 3` | P0 | ✅ |
| L6 | Methods on nested places (`adj[u].push(v)`) and on computed values (`input().trim()`) | P0 | ✅ |
| L7 | Smarter "all paths return" check for infinite loops | P1 | ✅ |
| L8 | `enum` and `match` (exhaustive) | P1 | ⏳ (still reserved) |
| L9 | Tuples or pairs (`(int, int)`) for returning two values | P1 | ⏳ (use a struct) |
| L10 | Ternary or `if` expressions | P2 | ⏳ |
| L11 | Struct equality and ordering, and `sort` with a key or comparator | P1 | ⏳ (sort works on primitives only) |
| L12 | Generic functions | P2 | ⏳ |
| L13 | Multi-file modules (`import`) | P2 | ⏳ (reserved) |
| L14 | Float literals with exponent (`1e9`), digit separators (`1_000_000`) | P2 | ⏳ |
| L15 | Empty array literal with an inferred type (`[]`) | P2 | ⏳ |

### 4.2 Types and collections

| # | Requirement | Pri | Status |
|---|---|---|---|
| T1 | Nested collections (`array<array<int>>`, `map<string, list<int>>`) | P0 | ✅ |
| T2 | `map<K, V>`: `[]`, `put`, `get`, `get_or`, `contains`, `remove`, `keys`, `values`, `len`, `clear` | P0 | ✅ |
| T3 | `set<T>`: `add`, `remove`, `contains`, `to_list`, `len`, `clear` | P0 | ✅ |
| T4 | Deterministic iteration order (insertion order) | P0 | ✅ |
| T5 | `sort`, `reverse`, `index_of`, `contains` on arrays and lists | P0 | ✅ |
| T6 | Priority queue / heap (`heap<T>`) for Dijkstra and scheduling | P1 | ⏳ (examples use O(V²) Dijkstra) |
| T7 | Deque, ordered map/set | P2 | ⏳ |
| T8 | Slicing (`list[a:b]`) | P2 | ⏳ (`substring` covers strings) |

### 4.3 Standard library

| # | Requirement | Pri | Status |
|---|---|---|---|
| S1 | String `+`, `+=`, and ordering `< <= > >=` | P0 | ✅ |
| S2 | `str`, `to_int`, `to_float`, `ord`, `chr` | P0 | ✅ |
| S3 | String methods: `contains`, `find`, `starts_with`, `ends_with`, `substring`, `upper`, `lower`, `trim`, `split`, `words`, `replace` | P0 | ✅ |
| S4 | `join(list<string>, sep)` | P0 | ✅ |
| S5 | Math: `abs`, `min`, `max`, `sqrt`, `pow`, `floor`, `ceil` | P0 | ✅ |
| S6 | Formatted output (`format("{} {}", a, b)`, fixed decimals) | P1 | ⏳ (use `str()` and `+`) |
| S7 | Fast bulk input (`read_ints()`, read all of stdin) | P1 | ⏳ (use `input().words()` + `parse_int`) |
| S8 | Bit operators `& | ^ << >>` | P1 | ⏳ (lexer reserves `&` and `|`) |
| S9 | Random numbers with a seed | P2 | ⏳ |

### 4.4 Backend, performance and tooling

| # | Requirement | Pri | Status |
|---|---|---|---|
| B1 | C backend: `break`, `continue`, constants | P0 | ✅ (verified against the interpreter) |
| B2 | C backend: collections, strings, structs, maps, for-in | P0 for judges | ✅ Whole language, with byte-identical parity to the interpreter (about 47× faster on a 3M sieve) |
| B3 | Interpreter speed (about 2.3 s per million loop iterations here) | P1 | ⏳ (bytecode VM or caching) |
| B4 | Judge mode: `cmm judge prog.cmm --tests dir/` comparing `.in` to `.out` with time and step limits | P1 | ⏳ |
| B5 | Formatter (`cmm fmt`) and linter (unused variables, unreachable code) | P2 | ⏳ |
| B6 | Language server (hover types, go-to-definition) for the VS Code extension | P2 | ⏳ |
| B7 | Playground examples for the new features | P1 | ✅ (examples 08 and 09) |
| B8 | Syntax highlighting for new keywords (web and VS Code) | P1 | ✅ |

### 4.5 Quality

| # | Requirement | Status |
|---|---|---|
| Q1 | Every diagnostic code has an explanation, a golden test, and a test proving the golden file triggers it | ✅ 77 codes, 78 golden programs |
| Q2 | Tests run against this checkout, not an installed copy | ✅ |
| Q3 | Example programs for the target domain, checked in CI | ✅ 7 programs in `examples/algorithms/` |
| Q4 | Docs match behaviour | ✅ README and CHANGELOG corrected |

---

## 5. What was added in v0.3 (reference)

```c
module demo;

const MOD = 1000000007;              // module constant (no function calls allowed)

struct Edge { to: int, weight: int } // struct; fields separated by commas

fn main() {
    // break / continue
    for (mut i = 0; i < 10; i += 1) {
        if (i % 2 == 0) { continue; }
        if (i > 7) { break; }
    }

    // for-in: arrays, lists, sets, strings, map keys (iterates a snapshot)
    for (w in "to be or not".words()) { print(w); }

    // strings
    let line = "  a,b  ";
    let parts = line.trim().split(",");
    print("first=" + parts[0] + " n=" + str(parts.len()));
    print("apple" < "banana");                       // true

    // nested collections and nested assignment
    mut grid = array<array<int>>(3, array<int>(3, 0));
    grid[1][2] += 5;

    // map / set
    mut freq = map<string, int>();
    freq["x"] = freq.get_or("x", 0) + 1;
    mut adj = map<int, list<int>>();
    adj[0] = list<int>();
    adj[0].push(4);                                  // mutate a nested value in place
    mut seen = set<int>();
    seen.add(3);

    // structs
    mut e = Edge { to: 2, weight: 7 };
    e.weight -= 1;

    // math and conversions
    print(pow(2, 10) + to_int(sqrt(16.0)) + abs(-3) + max(1, 2));
}
```

**Rules worth knowing**

* Struct, collection and map values are copied on assignment, on passing and on return, the same as v0.2 collections.
* `for (x in c)` binds `x` immutably and walks a snapshot, so changing `c` inside the loop does not change the iteration.
* `break` inside a `switch` leaves the enclosing loop (a C-- `switch` never falls through, so it has nothing to break).
* Map keys and set elements must be `int`, `string` or `bool` (E034). `sort`, `contains` and `index_of` need primitive elements (E043).
* A struct may contain a `list<Self>` (trees work), but not itself directly (E040).
* Methods that modify their receiver need a variable (E046); non-mutating methods work on any value.
* Newly reserved as keywords: `break continue in const struct map set`. Still reserved: `enum match import null defer loop as var type`.

**New diagnostics:** E032 to E046 (semantic) and R015 to R016 (runtime). All are listed with explanations in [`docs/errors.md`](errors.md).

---

## 6. Verification performed

| Check | Result |
|---|---|
| Full test suite | **654 passed** (445 before; the new tests are in `tests/test_v03.py` and `tests/test_codegen_c.py`, plus 17 new golden diagnostics) |
| Every golden error file triggers the code in its name | ✅ (new guard test) |
| 7 algorithm programs (`examples/algorithms/`): BFS, Dijkstra, knapsack DP, topological sort, bracket matching, word frequency (stdin), struct ranking | ✅ Outputs checked by hand, then pinned as `.out` files |
| C backend: `break` / `continue` / `const` compiled with `cc -std=c99 -Wall -Wextra -pedantic` | ✅ 0 warnings; native output identical to the interpreter |
| C backend compiles the whole language: every example, all 7 algorithm programs, 6 stress programs and 48 runtime-error programs match the interpreter byte for byte, with 0 warnings | ✅ Also clean under ASan, UBSan and `leaks` |
| All examples transpile, compile and match the interpreter | ✅ (18 of 18, including `examples/algorithms/`) |
| Web playground: all presets through `/api/run`, `/api/check`, `/api/ast`, `/api/tokens` | ✅ |

### Breaking changes from v0.2

* `break`, `continue`, `in`, `const`, `struct`, `map` and `set` are now keywords. Programs that used them as names must rename them.
* `string + string` and string ordering used to be E006 and are now valid.
* Programs may no longer define functions named `str`, `to_int`, `to_float`, `ord`, `chr`, `abs`, `min`, `max`, `sqrt`, `pow`, `floor`, `ceil` or `join` (E010).
* The version string is still `0.2.0`. Bumping to `0.3.0` (CLI, `pyproject.toml`, website badge) is left as a release decision.
