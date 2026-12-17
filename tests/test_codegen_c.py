"""Tests for the C99 backend (cmm/codegen_c.py and 'cmm transpile') per Section 16.

The backend's contract is parity: for every program, the native binary must
print exactly what 'cmm run' prints (stdout, stderr, exit code), and the
generated C must compile without a single warning under
'-std=c99 -Wall -Wextra -pedantic'.
"""

from pathlib import Path
import shutil
import re
import subprocess
import sys

import pytest

from cmm.ast_nodes import Block, Literal, Program, VarDecl
from cmm.codegen_c import generate_c
from cmm.errors import TranspileError
from cmm.lexer import tokenize
from cmm.parser import parse

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")

needs_cc = pytest.mark.skipif(CC is None, reason="No C99 compiler (cc/gcc/clang) found on system")

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "examples"
FIXTURES_DIR = Path(__file__).resolve().parent / "c_backend"

CFLAGS = ["-std=c99", "-Wall", "-Wextra", "-pedantic", "-Werror", "-O1"]


def run_cmd(cmd: list[str], cwd: Path | None = None, stdin: str = "") -> subprocess.CompletedProcess[str]:
    """Execute a subprocess command capturing output."""
    return subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=120)


def stdin_for(cmm_path: Path) -> str:
    in_path = cmm_path.with_suffix(".in")
    return in_path.read_text(encoding="utf-8") if in_path.is_file() else ""


def build_native(cmm_path: Path, tmp_path: Path) -> Path:
    """Transpile from the program's own folder (so diagnostics name the file
    the same way 'cmm run' does) and compile warning-free."""
    c_file = tmp_path / f"{cmm_path.stem}.c"
    res = run_cmd([sys.executable, "-m", "cmm", "transpile", cmm_path.name, "-o", str(c_file)], cwd=cmm_path.parent)
    assert res.returncode == 0, f"Transpile failed:\n{res.stderr}"
    bin_file = tmp_path / f"{cmm_path.stem}_bin"
    comp = run_cmd([CC, *CFLAGS, str(c_file), "-o", str(bin_file), "-lm"])
    assert comp.returncode == 0 and comp.stderr == "", f"C compilation was not clean:\n{comp.stderr}"
    return bin_file


def assert_parity(cmm_path: Path, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    stdin = stdin_for(cmm_path)
    interp = run_cmd([sys.executable, "-m", "cmm", "run", cmm_path.name], cwd=cmm_path.parent, stdin=stdin)
    native = run_cmd([str(build_native(cmm_path, tmp_path))], stdin=stdin)
    assert native.stdout == interp.stdout
    assert native.stderr == interp.stderr
    assert native.returncode == interp.returncode
    return native


# ============================================================================
# 1. Every example program, the algorithm suite, and backend stress programs
# ============================================================================

PROGRAMS = sorted(EXAMPLES_DIR.glob("*.cmm")) + sorted((EXAMPLES_DIR / "algorithms").glob("*.cmm"))
STRESS = sorted(FIXTURES_DIR.glob("*.cmm"))


@needs_cc
@pytest.mark.parametrize("cmm_path", PROGRAMS, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_native_matches_interpreter_on_examples(cmm_path: Path, tmp_path: Path) -> None:
    native = assert_parity(cmm_path, tmp_path)
    assert native.returncode == 0
    assert native.stdout == cmm_path.with_suffix(".out").read_text(encoding="utf-8")


@needs_cc
@pytest.mark.parametrize("cmm_path", STRESS, ids=lambda p: p.name)
def test_native_matches_interpreter_on_stress_programs(cmm_path: Path, tmp_path: Path) -> None:
    """Aliasing, copy-on-write, evaluation order, Unicode strings, float
    formatting, map ordering, nested paths and every builtin and method."""
    native = assert_parity(cmm_path, tmp_path)
    assert native.returncode == 0


# ============================================================================
# 2. Runtime errors: same diagnostic text (with explanations) and exit code 2
# ============================================================================

# R005 (step limit) is an interpreter-only safety net; native code has no step
# budget, so those programs would loop forever.
RUNTIME_ERRORS = (
    sorted(p for p in (EXAMPLES_DIR / "errors").glob("runtime_*.cmm") if "step_limit" not in p.name)
    + sorted(p for p in (REPO_ROOT / "tests" / "errors").glob("R*.cmm") if not p.name.startswith("R005"))
    + sorted((FIXTURES_DIR / "errors").glob("*.cmm"))
)


@needs_cc
@pytest.mark.parametrize("cmm_path", RUNTIME_ERRORS, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_native_matches_interpreter_on_runtime_errors(cmm_path: Path, tmp_path: Path) -> None:
    native = assert_parity(cmm_path, tmp_path)
    assert native.returncode == 2
    assert "runtime error" in native.stderr
    expected = cmm_path.with_suffix(".err")
    if expected.is_file():
        assert native.stderr == expected.read_text(encoding="utf-8")


# ============================================================================
# 3. Unit tests: let vs mut constness, constants, T001 guard
# ============================================================================

def test_let_variables_declared_const() -> None:
    """Verify that 'let' scalars are declared const and 'mut' are not (§16)."""
    ast = Program(
        line=1,
        col=1,
        module_name="main",
        body=Block(
            line=2,
            col=1,
            statements=[
                VarDecl(line=3, col=5, mutable=False, name="a", name_line=3, name_col=9,
                        init=Literal(type="int", value=10, line=3, col=13)),
                VarDecl(line=4, col=5, mutable=True, name="b", name_line=4, name_col=9,
                        init=Literal(type="int", value=20, line=4, col=13)),
            ],
        ),
    )
    c_code = generate_c(ast, "test.cmm", ["module main;", "fn main() {", "    let a = 10;", "    mut b = 20;", "}"])
    assert "const int64_t _v_1_a = INT64_C(10);" in c_code
    assert "int64_t _v_2_b = INT64_C(20);" in c_code


def test_int_literals_have_int64_type_on_every_platform():
    """A bare 123LL is long long, but int64_t (and PRId64) is long on
    64-bit Linux, so GCC -Werror=format rejected printf of a literal."""
    c_code = _gen("module m;\nfn main() {\n    print(9223372036854775807);\n    print(-5);\n}\n")
    assert 'printf("%" PRId64 "\\n", INT64_C(9223372036854775807));' in c_code


def test_operand_that_changes_a_list_runs_before_a_later_read():
    """t.pop() + t.len(): C may evaluate cmm_add's arguments in any order
    (GCC reads t.len() first), so the pop must run in its own statement."""
    c_code = _gen(
        "module m;\nfn main() {\n    mut t = list<int>();\n    t.push(1); t.push(2);\n"
        "    t.push(t.pop() + t.len());\n    print(t);\n}\n"
    )
    pop = re.search(r"int64_t (_t\d+) = cmm_seq_pop\(", c_code)
    assert pop, c_code
    assert re.search(rf"cmm_add\({pop.group(1)}, _v_\d+_t->len,", c_code), c_code


def _gen(source: str) -> str:
    return generate_c(parse(tokenize(source)), "t.cmm", source.splitlines(keepends=True))


def test_runtime_is_self_contained_and_minimal() -> None:
    """Only the runtime pieces a program uses are emitted, and the output
    includes nothing beyond the C99 standard library."""
    small = _gen("module m;\nfn main() {\n    print(1 + 2);\n}\n")
    assert "cmm_map_new" not in small and "cmm_str_case" not in small
    includes = {line for line in small.splitlines() if line.startswith("#include")}
    assert includes <= {f"#include <{h}>" for h in
                        ("stdint.h", "stdio.h", "stdlib.h", "string.h", "stdbool.h", "math.h", "float.h", "inttypes.h")}
    big = _gen('module m;\nfn main() {\n    mut m = map<string, int>();\n    m["a"] = 1;\n    print("x".upper());\n}\n')
    assert "cmm_map_put" in big or "cmm_map_slot" in big
    assert "cmm_str_case" in big


def test_transpile_reports_t001_for_programs_without_main() -> None:
    """T001 is now only an internal guard: every analyzed program transpiles,
    but generate_c still refuses ASTs it cannot handle instead of crashing."""
    with pytest.raises(TranspileError) as exc_info:
        _gen("module m;\nfn helper() {}\n")
    assert exc_info.value.code == "T001"
