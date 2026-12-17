"""Tests for the C-- v0.3 "algorithms edition" additions.

Covers break/continue, for-in, string operators and methods, conversions and
math built-ins, nested collections and nested assignment, map/set, structs,
module constants, method calls on computed values, the new diagnostics
(E032-E046, R015-R016), the algorithm example programs, the C backend's
support for break/continue/const, and a guard that every golden error test
really triggers the code in its file name.
"""

import io
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from cmm.analyzer import analyze
from cmm.codegen_c import generate_c
from cmm.errors import CmmError, CmmRuntimeError, LexError, ParseError
from cmm.interpreter import run
from cmm.lexer import normalize_source, tokenize
from cmm.parser import parse
from cmm.tokens import KEYWORDS, RESERVED_WORDS, TokenType

REPO_ROOT = Path(__file__).resolve().parent.parent


def parse_src(source: str):
    return parse(tokenize(normalize_source(source)))


def codes(source: str) -> list[str]:
    return [e.code for e in analyze(parse_src(source))]


def run_src(source: str, stdin_text: str = "") -> str:
    prog = parse_src(source)
    errors = analyze(prog)
    assert not errors, f"Semantic errors: {[(e.code, e.message) for e in errors]}"
    out = io.StringIO()
    run(prog, out=out, stdin=io.StringIO(stdin_text))
    return out.getvalue()


def main_src(body: str, top: str = "") -> str:
    return f"module t;\n{top}\nfn main() {{\n{body}\n}}\n"


def run_main(body: str, top: str = "", stdin_text: str = "") -> str:
    return run_src(main_src(body, top), stdin_text)


def runtime_error(body: str, top: str = "") -> CmmRuntimeError:
    with pytest.raises(CmmRuntimeError) as exc_info:
        run_main(body, top)
    return exc_info.value


# ============================================================================
# Keywords
# ============================================================================

def test_new_keywords_and_remaining_reserved_words() -> None:
    for word in ["break", "continue", "in", "const", "struct", "map", "set"]:
        assert word in KEYWORDS
        assert word not in RESERVED_WORDS
    assert tokenize("map")[0].type == TokenType.KW_MAP
    assert tokenize("set")[0].type == TokenType.KW_SET
    for word in ["enum", "match", "import", "null", "defer", "loop", "as", "var", "type"]:
        assert tokenize(word)[0].type == TokenType.RESERVED


# ============================================================================
# break / continue
# ============================================================================

def test_break_and_continue_in_all_loop_kinds() -> None:
    out = run_main("""
    mut s = 0;
    for (mut i = 0; i < 10; i += 1) {
        if (i == 2) { continue; }
        if (i == 5) { break; }
        s += i;
    }
    print(s);
    mut w = 0;
    while (true) { w += 1; if (w < 3) { continue; } break; }
    print(w);
    mut d = 0;
    do { d += 1; if (d == 4) { break; } continue; } while (d < 100);
    print(d);
    for (x in [1, 2, 3, 4]) { if (x == 3) { break; } print(x); }
    """)
    assert out == "8\n3\n4\n1\n2\n"


def test_continue_in_for_runs_the_update() -> None:
    # If continue skipped the update this would loop forever.
    assert run_main("mut n = 0; for (mut i = 0; i < 5; i += 1) { continue; } print(n);") == "0\n"


def test_break_only_leaves_innermost_loop() -> None:
    out = run_main("""
    mut pairs = 0;
    for (mut i = 0; i < 3; i += 1) {
        for (mut j = 0; j < 3; j += 1) {
            if (j == 1) { break; }
            pairs += 1;
        }
    }
    print(pairs);
    """)
    assert out == "3\n"


def test_break_inside_switch_leaves_the_loop() -> None:
    out = run_main("""
    mut i = 0;
    while (true) {
        i += 1;
        switch (i) {
            case 3: { break; }
            default: { }
        }
    }
    print(i);
    """)
    assert out == "3\n"


def test_break_outside_loop_is_e032() -> None:
    assert codes(main_src("break;")) == ["E032"]
    assert codes(main_src("if (true) { continue; }")) == ["E032"]
    assert codes("module t;\nfn f() { break; }\nfn main() { while (true) { f(); break; } }\n") == ["E032"]


def test_definitely_returns_with_infinite_loops() -> None:
    assert codes("module t;\nfn f() -> int { while (true) { return 1; } }\nfn main() { print(f()); }\n") == []
    assert codes("module t;\nfn f() -> int { for (;;) { return 1; } }\nfn main() { print(f()); }\n") == []
    # A loop that can be left with break may fall through: still E013.
    assert codes("module t;\nfn f() -> int { while (true) { break; } }\nfn main() { print(f()); }\n") == ["E013"]
    assert codes("module t;\nfn f(x: bool) -> int { do { if (x) { break; } return 1; } while (true); }\nfn main() { print(f(true)); }\n") == ["E013"]


# ============================================================================
# for-in
# ============================================================================

def test_for_in_over_each_iterable_kind() -> None:
    out = run_main("""
    for (c in "ab") { print(c); }
    mut l = list<int>(); l.push(5);
    for (x in l) { print(x); }
    mut s = set<string>(); s.add("z"); s.add("y");
    for (x in s) { print(x); }
    mut m = map<int, string>(); m[2] = "two"; m[1] = "one";
    for (k in m) { print(m[k]); }
    """)
    assert out == "a\nb\n5\nz\ny\ntwo\none\n"


def test_for_in_iterates_a_snapshot() -> None:
    out = run_main("""
    mut l = list<int>(); l.push(1); l.push(2);
    for (x in l) { l.push(x); }
    print(l);
    """)
    assert out == "[1, 2, 1, 2]\n"


def test_for_in_variable_is_immutable_and_scoped() -> None:
    assert codes(main_src("for (x in [1]) { x = 2; }")) == ["E003"]
    assert codes(main_src("for (x in [1]) { } print(x);")) == ["E001"]


def test_for_in_rejects_stack_and_numbers() -> None:
    assert codes(main_src("let s = stack<int>(); for (x in s) { }")) == ["E033"]
    assert codes(main_src("for (x in 5) { }")) == ["E033"]


# ============================================================================
# Strings
# ============================================================================

def test_string_concatenation_and_ordering() -> None:
    out = run_main("""
    mut s = "ab" + "cd";
    s += "!";
    print(s);
    print("apple" < "banana");
    print("b" >= "a");
    print("Z" < "a");
    """)
    assert out == "abcd!\ntrue\ntrue\ntrue\n"
    assert codes(main_src('let x = "a" + 1;')) == ["E006"]


def test_string_methods() -> None:
    out = run_main("""
    let s = "  Hello, World  ";
    let t = s.trim();
    print(t);
    print(t.upper() + "|" + t.lower());
    print(t.contains("World"));
    print(t.find("o"));
    print(t.find("xyz"));
    print(t.starts_with("Hell") && t.ends_with("ld"));
    print(t.substring(0, 5));
    print(t.replace("l", "L"));
    print("a,b,,c".split(","));
    print("  one two\tthree \\n".words());
    """)
    assert out == (
        "Hello, World\nHELLO, WORLD|hello, world\ntrue\n4\n-1\ntrue\nHello\n"
        'HeLLo, WorLd\n["a", "b", "", "c"]\n["one", "two", "three"]\n'
    )


def test_methods_on_computed_values() -> None:
    assert run_main('print("a b c".words().len()); print(join(["x", "y"], "+").upper());') == "3\nX+Y\n"
    assert codes(main_src('let x = "a b".words().pop();')) == ["E046"]


def test_string_method_runtime_errors() -> None:
    assert runtime_error('print("abc".substring(2, 9));').code == "R006"
    assert runtime_error('print("abc".substring(-1, 2));').code == "R006"
    assert runtime_error('print("abc".substring(2, 1));').code == "R016"
    assert runtime_error('print("abc".split(""));').code == "R016"
    assert runtime_error('print("abc".replace("", "x"));').code == "R016"


# ============================================================================
# Conversions and math built-ins
# ============================================================================

def test_conversion_builtins() -> None:
    out = run_main("""
    print(str(42) + str(1.5) + str(true));
    print(to_int(3.99));
    print(to_int(-3.99));
    print(to_float(7));
    print(ord("A"));
    print(chr(98));
    print(str([1, 2]));
    """)
    assert out == "421.5true\n3\n-3\n7.0\n65\nb\n[1, 2]\n"


def test_math_builtins() -> None:
    out = run_main("""
    print(abs(-5));
    print(abs(-2.5));
    print(min(3, 7));
    print(max(3, 7.5));
    print(min("pear", "apple"));
    print(sqrt(81));
    print(pow(3, 4));
    print(pow(2.0, -1.0));
    print(floor(-1.5));
    print(ceil(-1.5));
    """)
    assert out == "5\n2.5\n3\n7.5\napple\n9.0\n81\n0.5\n-2\n-1\n"


def test_math_builtin_errors() -> None:
    assert runtime_error("print(pow(2, 63));").code == "R001"
    assert runtime_error("print(pow(2, -1));").code == "R016"
    assert runtime_error("print(pow(-8.0, 0.5));").code == "R016"
    assert runtime_error("print(pow(10.0, 400.0));").code == "R004"
    assert runtime_error("print(sqrt(-1.0));").code == "R016"
    assert runtime_error("print(to_int(1.0e19));").code == "R001"
    assert runtime_error('print(ord("ab"));').code == "R016"
    assert runtime_error("print(chr(-1));").code == "R016"
    assert runtime_error("print(abs(-9223372036854775807 - 1));").code == "R001"
    assert run_main("print(pow(2, 62));") == "4611686018427387904\n"


def test_builtin_type_errors() -> None:
    assert codes(main_src('print(sqrt("4"));')) == ["E012"]
    assert codes(main_src("print(max(1));")) == ["E011"]
    assert codes(main_src('print(max(1, "a"));')) == ["E012"]
    assert codes(main_src("print(join([1, 2], \",\"));")) == ["E012"]
    assert codes("module t;\nfn max(a: int, b: int) -> int { return a; }\nfn main() {}\n") == ["E010"]


# ============================================================================
# Nested collections and nested assignment
# ============================================================================

def test_nested_arrays_and_lists() -> None:
    out = run_main("""
    mut grid = array<array<int>>(2, array<int>(3, 0));
    grid[1][2] = 5;
    grid[1][2] += 2;
    grid[0][0] -= 1;
    print(grid);
    print(grid[1].len());
    mut rows = list<list<string>>();
    rows.push(list<string>());
    rows[0].push("x");
    print(rows);
    let lit = [[1, 2], [3]];
    print(lit[1][0]);
    """)
    assert out == "[[-1, 0, 0], [0, 0, 7]]\n3\n[[\"x\"]]\n3\n"


def test_nested_collections_have_value_semantics() -> None:
    out = run_main("""
    mut a = array<array<int>>(2, array<int>(2, 0));
    mut row = a[0];
    row[0] = 9;
    mut b = a;
    b[1][1] = 4;
    print(a);
    print(row);
    print(b);
    """)
    # The fill value is copied for every row, and copies never alias.
    assert out == "[[0, 0], [0, 0]]\n[9, 0]\n[[0, 0], [0, 4]]\n"


def test_nested_assignment_errors() -> None:
    assert codes(main_src("let g = [[1]]; g[0][0] = 2;")) == ["E029"]
    assert codes(main_src("mut g = [[1]]; g[0][0] = \"x\";")) == ["E007"]
    assert codes(main_src("mut g = [[1]]; g[0][\"a\"] = 1;")) == ["E025"]
    assert codes(main_src('mut w = ["ab"]; w[0][0] = "x";')) == ["E030"]
    assert codes(main_src("mut g = [1]; g[0][0] = 1;")) == ["E024"]


def test_out_of_range_in_nested_index() -> None:
    assert runtime_error("mut g = [[1]]; g[0][3] = 1;").code == "R006"


# ============================================================================
# map and set
# ============================================================================

def test_map_operations() -> None:
    out = run_main("""
    mut m = map<string, int>();
    m["b"] = 2;
    m.put("a", 1);
    m["b"] += 10;
    print(m);
    print(m.len());
    print(m.contains("a"));
    print(m.get("b"));
    print(m.get_or("zzz", -1));
    print(m.keys());
    print(m.values());
    print(m.remove("a"));
    print(m);
    m.clear();
    print(m.is_empty());
    """)
    assert out == '{"b": 12, "a": 1}\n2\ntrue\n12\n-1\n["b", "a"]\n[12, 1]\n1\n{"b": 12}\ntrue\n'


def test_map_of_lists_mutated_in_place() -> None:
    out = run_main("""
    mut adj = map<int, list<int>>();
    adj[1] = list<int>();
    adj[1].push(3);
    adj[1].push(2);
    adj[1].sort();
    print(adj);
    """)
    assert out == "{1: [2, 3]}\n"


def test_set_operations() -> None:
    out = run_main("""
    mut s = set<int>();
    s.add(3); s.add(1); s.add(3);
    print(s);
    print(s.len());
    print(s.contains(1));
    s.remove(3);
    print(s.to_list());
    """)
    assert out == "{3, 1}\n2\ntrue\n[1]\n"


def test_map_and_set_errors() -> None:
    assert runtime_error('let m = map<string, int>(); print(m["x"]);').code == "R015"
    assert runtime_error('mut m = map<string, int>(); m["x"] += 1;').code == "R015"
    assert runtime_error("mut s = set<int>(); s.remove(1);").code == "R015"
    assert codes(main_src("let m = map<float, int>();")) == ["E034"]
    assert codes(main_src("let s = set<list<int>>();")) == ["E034"]
    assert codes(main_src('let m = map<string, int>(); print(m[1]);')) == ["E045"]
    assert codes(main_src("let m = map<int, int>(1);")) == ["E011"]
    assert codes(main_src("let s = set<int>(); s.add(1);")) == ["E028"]


# ============================================================================
# List / array utilities
# ============================================================================

def test_sort_reverse_index_of() -> None:
    out = run_main("""
    mut a = [3, 1, 2];
    a.sort();
    print(a);
    a.reverse();
    print(a);
    print(a.index_of(1));
    print(a.index_of(9));
    print(a.contains(2));
    mut w = list<string>(); w.push("b"); w.push("a");
    w.sort();
    print(w);
    """)
    assert out == "[1, 2, 3]\n[3, 2, 1]\n2\n-1\ntrue\n[\"a\", \"b\"]\n"


def test_sort_needs_comparable_elements() -> None:
    assert codes(main_src("mut g = list<list<int>>(); g.sort();")) == ["E043"]
    assert codes(main_src("let g = [[1]]; print(g.contains([1]));")) == ["E043"]


# ============================================================================
# Structs
# ============================================================================

POINT = "struct Point { x: int, y: int }"


def test_struct_literal_field_access_and_printing() -> None:
    out = run_main("""
    let p = Point { y: 2, x: 1 };
    print(p);
    print(p.x + p.y);
    print(Point { x: 5, y: 6 }.y);
    """, POINT)
    # Printed in declaration order regardless of literal order.
    assert out == "Point { x: 1, y: 2 }\n3\n6\n"


def test_struct_field_assignment_and_value_semantics() -> None:
    out = run_main("""
    mut p = Point { x: 1, y: 2 };
    p.x += 10;
    mut q = p;
    q.y = 99;
    print(p);
    print(q);
    mut pts = list<Point>();
    pts.push(p);
    pts[0].y = -1;
    print(pts);
    print(p.y);
    """, POINT)
    assert out == "Point { x: 11, y: 2 }\nPoint { x: 11, y: 99 }\n[Point { x: 11, y: -1 }]\n2\n"


def test_structs_as_parameters_and_return_values() -> None:
    src = """module t;
struct Point { x: int, y: int }
fn moved(p: Point, dx: int) -> Point {
    mut q = p;
    q.x += dx;
    return q;
}
fn main() {
    let a = Point { x: 0, y: 0 };
    let b = moved(a, 5);
    print(a.x);
    print(b.x);
}
"""
    assert run_src(src) == "0\n5\n"


def test_struct_with_collection_and_nested_struct_fields() -> None:
    out = run_main("""
    mut t = Tree { label: "root", kids: list<Tree>(), pos: Point { x: 0, y: 0 } };
    t.kids.push(Tree { label: "leaf", kids: list<Tree>(), pos: Point { x: 1, y: 1 } });
    t.kids[0].pos.x = 7;
    print(t.kids[0].pos.x);
    print(t.kids.len());
    """, POINT + "\nstruct Tree { label: string, kids: list<Tree>, pos: Point }")
    assert out == "7\n1\n"


def test_struct_errors() -> None:
    assert codes(main_src("let p = Point { x: 1 };", POINT)) == ["E038"]
    assert codes(main_src("let p = Point { x: 1, y: 2, z: 3 };", POINT)) == ["E037"]
    assert codes(main_src("let p = Point { x: 1, y: 2 }; print(p.z);", POINT)) == ["E037"]
    assert codes(main_src("let p = Point { x: 1.5, y: 2 };", POINT)) == ["E044"]
    assert codes(main_src("let p = Point { x: 1, x: 1, y: 2 };", POINT)) == ["E039"]
    assert codes(main_src("let p = Pointt { x: 1 };", POINT)) == ["E035"]
    assert codes(main_src("let p = Point { x: 1, y: 2 }; p.x = 3;", POINT)) == ["E029"]
    assert codes(main_src("", "struct A { b: B }\nstruct B { a: A }")) == ["E040", "E040"]
    assert codes(main_src("", "struct A { x: int }\nstruct A { y: int }")) == ["E036"]
    assert codes(main_src("", "struct A { x: int, x: int }")) == ["E039"]
    assert codes("module t;\nfn f(p: Missing) {}\nfn main() {}\n") == ["E035"]
    assert codes(main_src("let x = 5; print(x.y);")) == ["E037"]


# ============================================================================
# Module constants
# ============================================================================

def test_constants_visible_in_every_function_and_shadowable() -> None:
    src = """module t;
const BASE = 10;
const LIMIT = BASE * 3;
const WORDS = ["a", "b"];
fn scaled(x: int) -> int { return x * BASE; }
fn main() {
    print(LIMIT);
    print(scaled(2));
    print(WORDS[1]);
    let BASE = 1;
    print(BASE);
}
"""
    assert run_src(src) == "30\n20\nb\n1\n"


def test_constant_errors() -> None:
    assert codes(main_src("LIMIT = 2;", "const LIMIT = 1;")) == ["E042"]
    assert codes(main_src("L[0] = 2;", "const L = [1];")) == ["E042"]
    assert codes(main_src('S.push("x");', 'const S = list<string>();')) == ["E042"]
    assert codes(main_src("", 'const X = parse_int("1");')) == ["E041"]
    assert codes(main_src("", "const X = 1;\nconst X = 2;")) == ["E002"]
    assert codes(main_src("", "const X = Y;\nconst Y = 1;")) == ["E001"]


def test_constant_runtime_error_is_reported() -> None:
    assert runtime_error("print(X);", "const X = 1 / 0;").code == "R002"


# ============================================================================
# Parser details
# ============================================================================

def test_top_level_still_requires_a_function() -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_src("module t;\nconst X = 1;\n")
    assert exc_info.value.code == "S001"
    assert "'fn'" in exc_info.value.message


def test_field_without_call_or_assignment_is_s001() -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_src(main_src("s.len;"))
    assert exc_info.value.message == "expected '(' or assignment operator, found ';'"


def test_nested_type_depth_is_limited() -> None:
    deep = "list<" * 210 + "int" + ">" * 210
    with pytest.raises(ParseError) as exc_info:
        parse_src(main_src(f"let x = {deep}();"))
    assert exc_info.value.code == "S004"


# ============================================================================
# Example programs (examples/algorithms)
# ============================================================================

ALGO_EXAMPLES = sorted((REPO_ROOT / "examples" / "algorithms").glob("*.cmm"))


@pytest.mark.parametrize("path", ALGO_EXAMPLES, ids=lambda p: p.stem)
def test_algorithm_examples(path: Path) -> None:
    stdin_path = path.with_suffix(".in")
    stdin_text = stdin_path.read_text(encoding="utf-8") if stdin_path.exists() else ""
    expected = path.with_suffix(".out").read_text(encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-m", "cmm", "run", str(path)],
        cwd=str(REPO_ROOT),
        input=stdin_text,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    assert res.stdout == expected


def test_there_are_algorithm_examples() -> None:
    assert len(ALGO_EXAMPLES) >= 7


# ============================================================================
# C backend
# ============================================================================

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")

C_BACKEND_PROGRAM = """module cback;
const LIMIT = 5;
const HALF = LIMIT / 2;
const RATE = 0.5;
const NAME = "count";
const LOUD = true;
fn main() {
    print(NAME);
    mut total = 0;
    for (mut i = 0; i < 100; i += 1) {
        if (i % 2 == 0) { continue; }
        if (i > LIMIT * 2) { break; }
        total += i;
    }
    print(total);
    mut k = 0;
    while (true) { k += HALF; if (k > 7) { break; } }
    print(k);
    mut d = 0;
    do { d += 1; if (d < 3) { continue; } break; } while (true);
    print(d);
    print(RATE);
    print(LOUD);
}
"""


def test_c_backend_supports_break_continue_and_constants() -> None:
    lines = C_BACKEND_PROGRAM.splitlines(keepends=True)
    c_code = generate_c(parse_src(C_BACKEND_PROGRAM), "cback.cmm", lines)
    assert "break;" in c_code and "continue;" in c_code
    assert "static const int64_t _c_LIMIT = INT64_C(5);" in c_code
    assert "static const int64_t _c_HALF = INT64_C(2);" in c_code
    assert "static const double _c_RATE = 0.5;" in c_code


@pytest.mark.skipif(CC is None, reason="no C compiler available")
def test_c_backend_output_matches_interpreter(tmp_path: Path) -> None:
    src_path = tmp_path / "cback.cmm"
    src_path.write_text(C_BACKEND_PROGRAM, encoding="utf-8")
    c_path = tmp_path / "cback.c"
    bin_path = tmp_path / "cback"
    res = subprocess.run([sys.executable, "-m", "cmm", "transpile", str(src_path), "-o", str(c_path)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    comp = subprocess.run([CC, "-std=c99", "-Wall", "-Wextra", "-O2", str(c_path), "-o", str(bin_path), "-lm"], capture_output=True, text=True)
    assert comp.returncode == 0, comp.stderr
    assert "warning" not in comp.stderr
    native = subprocess.run([str(bin_path)], capture_output=True, text=True)
    assert native.stdout == run_src(C_BACKEND_PROGRAM)
    assert native.stdout == "count\n25\n8\n3\n0.5\ntrue\n"


@pytest.mark.parametrize("body,top", [
    ('let s = "a" + "b"; print(s);', ""),
    ('let b = "a" < "b"; print(b);', ""),
    ("for (x in \"ab\") { print(x); }", ""),
    ("let m = map<int, int>(); print(m);", ""),
    ("print(P { x: 1 });", "struct P { x: int }"),
    ("print(sqrt(4.0));", ""),
    ("print(L[0]);", "const L = [1];"),
])
def test_c_backend_supports_v03_features(body: str, top: str) -> None:
    # Each of these was rejected with T001 before the C backend gained
    # strings, collections and structs; parity is checked in test_codegen_c.
    src = main_src(body, top)
    c_code = generate_c(parse_src(src), "t.cmm", src.splitlines(keepends=True))
    assert "int main(void)" in c_code


# ============================================================================
# Golden error tests really trigger the code they are named after
# ============================================================================

GOLDEN = sorted((REPO_ROOT / "tests" / "errors").glob("*.cmm"))


@pytest.mark.parametrize("path", GOLDEN, ids=lambda p: p.stem)
def test_golden_file_triggers_its_named_code(path: Path) -> None:
    code = path.stem.split("_")[0]
    source = normalize_source(path.read_text(encoding="utf-8"))
    found: list[str] = []
    try:
        prog = parse(tokenize(source))
        errors = analyze(prog)
        found = [e.code for e in errors]
        if not errors:
            max_steps = 10 if code == "R005" else None
            run(prog, out=io.StringIO(), max_steps=max_steps, stdin=io.StringIO(""))
    except CmmError as e:
        found.append(e.code)
    assert code in found, f"{path.name} should trigger {code}, got {found}"
