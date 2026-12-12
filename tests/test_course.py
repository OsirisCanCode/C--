"""The course can never drift from the language.

Every runnable example must print exactly the output the lesson shows, every
"mistake" example must really fail with a diagnostic, and every exercise
solution must pass all of its tests while the starter code passes none
(a starter that already passes would make the exercise meaningless).
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "web"))

import course_content as cc  # noqa: E402
from cmm.analyzer import analyze  # noqa: E402
from cmm.errors import CmmError  # noqa: E402
from cmm.interpreter import Interpreter  # noqa: E402
from cmm.lexer import normalize_source, tokenize  # noqa: E402
from cmm.parser import parse  # noqa: E402


def run(source: str, stdin: str = "") -> tuple[str, str | None]:
    """Return (stdout, error code or None)."""
    out = io.StringIO()
    try:
        prog = parse(tokenize(normalize_source(source)))
        errors = analyze(prog)
        if errors:
            return out.getvalue(), errors[0].code
        Interpreter(out=out, max_steps=5_000_000, stdin=io.StringIO(stdin)).run_program(prog)
    except CmmError as e:
        return out.getvalue(), e.code
    return out.getvalue(), None


EXAMPLES = [
    pytest.param(block, id=f"{track.slug}/{lesson.slug}#{i}")
    for track, _, _, lesson in cc.all_lessons()
    for i, block in enumerate(lesson.blocks)
    if block.kind == "code" and block.run
]
MISTAKES = [
    pytest.param(block, id=f"{track.slug}/{lesson.slug}#{i}")
    for track, _, _, lesson in cc.all_lessons()
    for i, block in enumerate(lesson.blocks)
    if block.kind == "diag"
]
EXERCISES = [
    pytest.param(ex, id=f"{track.slug}/{lesson.slug}/{ex.id}")
    for track, _, _, lesson in cc.all_lessons()
    for ex in lesson.exercises
]


@pytest.mark.parametrize("block", EXAMPLES)
def test_example_prints_what_the_lesson_shows(block: cc.Block) -> None:
    out, err = run(block.text, block.stdin)
    assert err is None, f"example failed with {err}"
    assert out == block.output


@pytest.mark.parametrize("block", MISTAKES)
def test_mistake_example_really_fails(block: cc.Block) -> None:
    _, err = run(block.text)
    assert err is not None, "a 'mistake' example must produce a diagnostic"


@pytest.mark.parametrize("ex", EXERCISES)
def test_solution_passes_every_test(ex: cc.Exercise) -> None:
    assert ex.tests, "every exercise needs tests"
    for t in ex.tests:
        out, err = run(ex.solution, t.stdin)
        assert err is None, f"{t.label}: solution failed with {err}"
        assert out == t.expected, t.label


@pytest.mark.parametrize("ex", EXERCISES)
def test_starter_compiles_and_does_not_already_pass(ex: cc.Exercise) -> None:
    prog = parse(tokenize(normalize_source(ex.starter)))
    assert not analyze(prog), "starter code must compile so learners begin from a working program"
    passing = [t for t in ex.tests if run(ex.starter, t.stdin) == (t.expected, None)]
    assert len(passing) < len(ex.tests), "starter code must not already pass every test"


def test_course_structure() -> None:
    slugs = [(t.slug, l.slug) for t, _, _, l in cc.all_lessons()]
    assert len(slugs) == len(set(slugs)), "lesson slugs must be unique within a track"
    for track in cc.TRACKS:
        for lesson in track.lessons():
            ids = [e.id for e in lesson.exercises]
            assert len(ids) == len(set(ids))
            assert lesson.exercises, f"{lesson.slug} has no exercise"
