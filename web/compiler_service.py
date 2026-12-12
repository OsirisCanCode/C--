"""The C-- compiler as a service: run, check, transpile, inspect and grade.

Shared by the local web server (web/server.py) and the in-browser runtime
(Pyodide, see web/py/worker.js), so both answer every request identically.
"""

from __future__ import annotations

import io
import time
import traceback
from typing import Any, Dict

from cmm.lexer import normalize_source, tokenize
from cmm.parser import parse
from cmm.analyzer import analyze
from cmm.interpreter import Interpreter
from cmm.codegen_c import generate_c
from cmm.diagnostic_render import render_diagnostic
from cmm.astprint import format_tokens, format_ast
from cmm.errors import CmmError, LexError, ParseError, SemanticError, CmmRuntimeError, TranspileError
import course_content


GRADE_MAX_STEPS = 3_000_000     # per test; generous for the course, still stops runaway loops
GRADE_MAX_OUTPUT = 4000         # characters of a learner's output echoed back per test

SAMPLE_PRESETS = {
    "factorial": {
        "title": "1. Factorial & Pure Recursion",
        "description": "Demonstrates typed function declaration, pure recursion, and call stack safety.",
        "code": """module main;

// A recursive function computing factorial.
fn factorial(n: int) -> int {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

fn main() {
    let num = 6;
    let result = factorial(num);
    print("Factorial computation:");
    print(result);
}
"""
    },
    "collections": {
        "title": "2. Dynamic Lists & Slices",
        "description": "Demonstrates heap-managed dynamic lists with push, pop, insert, remove, and contains.",
        "code": """module main;

fn main() {
    mut fruits = list<string>();
    fruits.push("apple");
    fruits.push("banana");
    fruits.push("cherry");
    
    fruits.insert(1, "blueberry");
    
    print("Total fruits in list:");
    print(fruits.len());
    
    print("Contains 'banana'?");
    print(fruits.contains("banana"));
    
    print("Removed item at index 1:");
    print(fruits.remove(1));
    
    print("Popped last fruit:");
    print(fruits.pop());
}
"""
    },
    "stack_queue": {
        "title": "3. LIFO Stacks & FIFO Queues",
        "description": "Type-safe native ADTs without manual pointer management.",
        "code": """module main;

fn main() {
    // 1. LIFO Stack (Last In, First Out)
    mut nav_history = stack<string>();
    nav_history.push("Page 1: Home");
    nav_history.push("Page 2: Dashboard");
    nav_history.push("Page 3: Profile");
    
    print("Top page via .peek():");
    print(nav_history.peek());
    
    print("Back button (pop):");
    print(nav_history.pop());
    
    // 2. FIFO Queue (First In, First Out)
    mut job_queue = queue<int>();
    job_queue.enqueue(101);
    job_queue.enqueue(102);
    job_queue.enqueue(103);
    
    print("First job to service (dequeue):");
    print(job_queue.dequeue());
}
"""
    },
    "value_semantics": {
        "title": "4. Deep-Copy Value Semantics (No Aliasing)",
        "description": "Proves that copying or passing collections copies state completely, eliminating dangling references.",
        "code": """module main;

fn modify_copy(items: list<int>) {
    mut local_list = items;
    local_list.push(999);
    print("Inside modify_copy, length is:");
    print(local_list.len());
}

fn main() {
    mut original = list<int>();
    original.push(10);
    original.push(20);
    
    modify_copy(original);
    
    print("Caller original list length (still 2!):");
    print(original.len());
}
"""
    },
    "switch_matching": {
        "title": "5. Multi-Branch Switch-Case",
        "description": "Multi-branch pattern matching on integers and strings with mandatory break.",
        "code": """module main;

fn main() {
    let command = "start";
    
    switch (command) {
        case "start": {
            print("Server starting on port 8080...");
        }
        case "stop": {
            print("Server shutting down.");
        }
        default: {
            print("Unknown server directive.");
        }
    }
    
    let day = 3;
    switch (day) {
        case 1: { print("Monday"); }
        case 2: { print("Tuesday"); }
        case 3: { print("Wednesday"); }
        default: { print("Weekend"); }
    }
}
"""
    },
    "transpile_demo": {
        "title": "6. C99 Transpilation Showcase",
        "description": "Program suitable for immediate transpilation into hardened ISO C99 code.",
        "code": """module main;

fn main() {
    let base = 100;
    let multiplier = 5;
    mut sum = 0;
    
    for (mut i = 1; i <= 5; i = i + 1) {
        sum = sum + i * multiplier;
    }
    
    let total = base + sum;
    print("Transpiled C99 Computation Result:");
    print(total);
}
"""
    },
    "error_diagnostic": {
        "title": "7. Friendly Diagnostics & Typo Correction",
        "description": "Trigger the human-centric error engine with a typo to see the Levenshtein suggestion.",
        "code": """module main;

fn main() {
    let maximum_score = 100;
    // Deliberate typo below: 'maximum_scor' instead of 'maximum_score'
    mut current = maximum_scor + 10;
    print(current);
}
"""
    },
    "algorithms_bfs": {
        "title": "8. Algorithms: Shortest Path with BFS",
        "description": "Breadth-first search over a maze using nested arrays, a queue, break/continue and constants.",
        "code": """module grid_bfs;

// Shortest path through a maze with breadth-first search.
// '#' is a wall, 'S' the start and 'E' the exit.
// Shows: nested arrays, queue<int>, break, string indexing, const.

const WALL = "#";
const UNSEEN = -1;

fn main() {
    let maze = [
        "S.#.....",
        ".##.###.",
        "....#...",
        ".##...#E"
    ];
    let rows = maze.len();
    let cols = maze[0].len();

    mut dist = array<array<int>>(rows, array<int>(cols, UNSEEN));
    mut todo = queue<int>();
    dist[0][0] = 0;
    todo.enqueue(0);

    let dr = [1, -1, 0, 0];
    let dc = [0, 0, 1, -1];
    mut answer = UNSEEN;

    while (!todo.is_empty()) {
        let cell = todo.dequeue();
        let r = cell / cols;
        let c = cell % cols;
        if (maze[r][c] == "E") {
            answer = dist[r][c];
            break;
        }
        for (mut k = 0; k < 4; k += 1) {
            let nr = r + dr[k];
            let nc = c + dc[k];
            if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) {
                continue;
            }
            if (maze[nr][nc] == WALL || dist[nr][nc] != UNSEEN) {
                continue;
            }
            dist[nr][nc] = dist[r][c] + 1;
            todo.enqueue(nr * cols + nc);
        }
    }

    print("shortest path length: " + str(answer));
}
"""
    },
    "maps_structs": {
        "title": "9. Maps, Sets & Structs",
        "description": "Word counting with map<string, int>, de-duplication with set<int>, and a list of structs updated in place.",
        "code": """module main;

// Maps, sets and structs: the everyday tools of algorithm problems.

struct Student {
    name: string,
    score: int,
}

fn main() {
    // map<string, int>: count words
    mut counts = map<string, int>();
    for (w in "to be or not to be".words()) {
        counts[w] = counts.get_or(w, 0) + 1;
    }
    print(counts);

    // set<int>: remove duplicates
    mut seen = set<int>();
    for (x in [4, 1, 4, 2, 1]) {
        seen.add(x);
    }
    print(seen);

    // list of structs, updated in place
    mut class = list<Student>();
    class.push(Student { name: "Asha", score: 81 });
    class.push(Student { name: "Ben", score: 95 });
    class[0].score += 10;

    mut best = class[0];
    for (s in class) {
        if (s.score > best.score) {
            best = s;
        }
    }
    print("top: " + best.name + " (" + str(best.score) + ")");
}
"""
    }
}


class CompilerService:
    """Wrapper around the C-- compiler pipeline."""

    @staticmethod
    def run_code(code_str: str, help_enabled: bool = True, stdin: str = "") -> Dict[str, Any]:
        normalized = normalize_source(code_str)
        source_lines = normalized.splitlines(keepends=True)
        path_str = "playground.cmm"

        # 1. Lex
        try:
            tokens = tokenize(normalized)
        except LexError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "lexer", "error": err_msg, "exit_code": 1}

        # 2. Parse
        try:
            ast = parse(tokens)
        except ParseError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "parser", "error": err_msg, "exit_code": 1}

        # 3. Analyze
        sem_errors = analyze(ast)
        if sem_errors:
            sem_errors.sort(key=lambda err: (err.line, err.col))
            rendered_errors = [render_diagnostic(err, path_str, source_lines, help_enabled=help_enabled) for err in sem_errors]
            return {"success": False, "stage": "analyzer", "error": "\n".join(rendered_errors), "exit_code": 1}

        # 4. Interpret
        out_buf = io.StringIO()
        # Never the server's own stdin: input() reads only what the request supplied
        interp = Interpreter(out=out_buf, max_steps=100000, stdin=io.StringIO(stdin))
        try:
            interp.run_program(ast)
            output = out_buf.getvalue()
            return {"success": True, "stage": "interpreter", "output": output, "exit_code": 0}
        except CmmRuntimeError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "runtime", "error": err_msg, "exit_code": 2}
        except Exception as e:
            return {"success": False, "stage": "internal", "error": f"Internal Error: {str(e)}\n{traceback.format_exc()}", "exit_code": 3}

    @staticmethod
    def check_code(code_str: str, help_enabled: bool = True) -> Dict[str, Any]:
        """Run the static front-end (lex, parse, analyze) without executing the program."""
        normalized = normalize_source(code_str)
        source_lines = normalized.splitlines(keepends=True)
        path_str = "playground.cmm"

        try:
            tokens = tokenize(normalized)
        except LexError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "lexer", "error": err_msg, "exit_code": 1}

        try:
            ast = parse(tokens)
        except ParseError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "parser", "error": err_msg, "exit_code": 1}

        sem_errors = analyze(ast)
        if sem_errors:
            sem_errors.sort(key=lambda err: (err.line, err.col))
            rendered_errors = [render_diagnostic(err, path_str, source_lines, help_enabled=help_enabled) for err in sem_errors]
            return {"success": False, "stage": "analyzer", "error": "\n".join(rendered_errors), "exit_code": 1}

        return {"success": True, "stage": "analyzer", "exit_code": 0}

    @staticmethod
    def transpile_code(code_str: str, help_enabled: bool = True) -> Dict[str, Any]:
        normalized = normalize_source(code_str)
        source_lines = normalized.splitlines(keepends=True)
        path_str = "playground.cmm"

        try:
            tokens = tokenize(normalized)
        except LexError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "lexer", "error": err_msg}

        try:
            ast = parse(tokens)
        except ParseError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "parser", "error": err_msg}

        sem_errors = analyze(ast)
        if sem_errors:
            sem_errors.sort(key=lambda err: (err.line, err.col))
            rendered_errors = [render_diagnostic(err, path_str, source_lines, help_enabled=help_enabled) for err in sem_errors]
            return {"success": False, "stage": "analyzer", "error": "\n".join(rendered_errors)}

        try:
            c_code = generate_c(ast, path_str, source_lines)
            return {"success": True, "c_code": c_code}
        except TranspileError as e:
            err_msg = render_diagnostic(e, path_str, source_lines, help_enabled=help_enabled)
            return {"success": False, "stage": "transpiler", "error": err_msg}
        except Exception as e:
            return {"success": False, "stage": "internal", "error": f"Transpilation Failed: {str(e)}"}

    @staticmethod
    def grade(track: str, lesson: str, exercise: str, code_str: str) -> Dict[str, Any]:
        """Run a course solution against every test of one exercise."""
        ex = course_content.find_exercise(track, lesson, exercise)
        if ex is None:
            return {"success": False, "verdict": "unknown", "error": "Unknown exercise"}
        normalized = normalize_source(code_str)
        source_lines = normalized.splitlines(keepends=True)
        path_str = "solution.cmm"
        try:
            ast = parse(tokenize(normalized))
            sem_errors = analyze(ast)
            if sem_errors:
                sem_errors.sort(key=lambda err: (err.line, err.col))
                raise sem_errors[0]
        except CmmError as e:
            return {"success": True, "verdict": "compile_error", "code": e.code, "line": e.line,
                    "diagnostic": render_diagnostic(e, path_str, source_lines, help_enabled=True), "tests": []}

        results = []
        for test in ex.tests:
            out_buf = io.StringIO()
            entry: Dict[str, Any] = {"label": test.label}
            started = time.perf_counter()
            try:
                Interpreter(out=out_buf, max_steps=GRADE_MAX_STEPS, stdin=io.StringIO(test.stdin)).run_program(ast)
                entry["status"] = "pass" if out_buf.getvalue() == test.expected else "fail"
            except CmmRuntimeError as e:
                entry["status"] = "step_limit" if e.code == "R005" else "runtime_error"
                entry["code"] = e.code
                entry["diagnostic"] = render_diagnostic(e, path_str, source_lines, help_enabled=True)
            entry["ms"] = round((time.perf_counter() - started) * 1000, 1)
            output = out_buf.getvalue()
            entry["output"] = output if len(output) <= GRADE_MAX_OUTPUT else output[:GRADE_MAX_OUTPUT] + "\n…"
            results.append(entry)

        statuses = [r["status"] for r in results]
        if all(st == "pass" for st in statuses):
            verdict = "accepted"
        elif "runtime_error" in statuses:
            verdict = "runtime_error"
        elif "step_limit" in statuses:
            verdict = "step_limit"
        else:
            verdict = "wrong_answer"
        return {"success": True, "verdict": verdict, "passed": statuses.count("pass"), "total": len(statuses),
                "tests": results}

    @staticmethod
    def inspect_ast(code_str: str) -> Dict[str, Any]:
        normalized = normalize_source(code_str)
        source_lines = normalized.splitlines(keepends=True)
        try:
            tokens = tokenize(normalized)
            ast = parse(tokens)
            return {"success": True, "ast": format_ast(ast)}
        except CmmError as e:
            err_msg = render_diagnostic(e, "playground.cmm", source_lines, help_enabled=True)
            return {"success": False, "error": err_msg}

    @staticmethod
    def inspect_tokens(code_str: str) -> Dict[str, Any]:
        normalized = normalize_source(code_str)
        source_lines = normalized.splitlines(keepends=True)
        try:
            tokens = tokenize(normalized)
            return {"success": True, "tokens": format_tokens(tokens)}
        except LexError as e:
            err_msg = render_diagnostic(e, "playground.cmm", source_lines, help_enabled=True)
            return {"success": False, "error": err_msg}
