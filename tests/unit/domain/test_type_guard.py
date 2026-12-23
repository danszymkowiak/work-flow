import pytest
from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.type_guard import Kind, Snapshot, describe, find, on_push, on_stop, unexplained

IGNORE = "x = f()  # type: ignore[arg-type]\n"


def found(before: str, after: str) -> list[tuple[Kind, str]]:
    findings = find(Snapshot({"a.py": before}, {"a.py": after}))
    return [(Kind(f.kind), f.text) for f in findings]


@pytest.mark.parametrize(
    "line",
    [
        "x = 1  # type: ignore",
        "x = 1  # type: ignore[assignment]",
        "x = 1  #type:ignore[assignment]",
        "x = 1  # pyright: ignore",
        "x = 1  # pyright: ignore[reportFoo]",
        "# pyright: basic",
        "# mypy: ignore-errors",
        "# mypy: disable-error-code=arg-type",
        "# mypy: disallow-any-generics, ignore-errors",
        "# mypy: disallow-any-generics=False",
        "# pyright: strict, reportFoo=false",
        "x = 1  # noqa",
        "x = 1  # NOQA",
        "x = 1  # noqa: ANN401",
        "x = 1  # noqa: S603, TID251",
        "x = 1  # noqa: PGH",
        "# ruff: noqa",
        "# flake8: noqa",
        "# ruff: noqa: ANN401",
        "# ruff: disable[ANN401]",
        "x = 1  # noqa: E501  # type: ignore[assignment]",
    ],
)
def test_a_new_suppression_is_found(line: str) -> None:
    assert found("", f"{line}\n") == [(Kind.IGNORE, line)]


@pytest.mark.parametrize(
    "line",
    [
        "x = 1  # noqa: S603 - fixed arguments",
        "# ruff: noqa: D100",
        "# ruff: disable[E501]",
        "# the type: ignore comment is banned",
        's = "# type: ignore"',
        "# noqable",
        "# pyright: strict",
        "# pyright: strict, reportFoo=true",
        "# mypy: disallow-any-generics, warn-return-any=True",
        "x = 1  # typed: yes",
    ],
)
def test_other_comments_and_strings_are_not_found(line: str) -> None:
    assert found("", f"{line}\n") == []


@pytest.mark.parametrize(
    "source",
    [
        "from typing import cast\ny = cast(int, x)\n",
        "from typing import cast as c\ny = c(int, x)\n",
        "import typing\ny = typing.cast(int, x)\n",
        "import typing_extensions as t\ny = t.cast(int, x)\n",
        "from typing import no_type_check\n@no_type_check\ndef f(): ...\n",
    ],
)
def test_a_new_cast_is_found_under_any_name(source: str) -> None:
    assert found("", source) == [(Kind.CAST, source.splitlines()[1])]


@pytest.mark.parametrize(
    "source",
    ["def cast(x): ...\ncast(1)\n", "import numpy as np\nnp.cast(1)\n", "import typing\ntyping.get_args(1)\n"],
)
def test_a_cast_that_is_not_typings_is_not_found(source: str) -> None:
    assert found("", source) == []


def test_editing_a_line_that_already_has_an_ignore_is_not_new() -> None:
    assert found(IGNORE, "renamed = f(1)  # type: ignore[arg-type]\n") == []


def test_dropping_a_code_is_not_new_but_widening_is() -> None:
    two = "x = f()  # type: ignore[arg-type, assignment]\n"

    assert found(two, IGNORE) == []
    assert found(IGNORE, two) == [(Kind.IGNORE, two.strip())]
    assert found(IGNORE, "x = f()  # type: ignore\n") == [(Kind.IGNORE, "x = f()  # type: ignore")]


def test_the_new_line_is_reported_not_the_old_one() -> None:
    new = "y = g()  # type: ignore[arg-type]\n"

    assert found(IGNORE, new + IGNORE) == [(Kind.IGNORE, new.strip())]


def test_a_repeated_identical_line_is_found() -> None:
    assert found(IGNORE, IGNORE * 2) == [(Kind.IGNORE, IGNORE.strip())]


def test_code_moved_to_another_file_keeps_its_ignore() -> None:
    assert find(Snapshot({"a.py": IGNORE}, {"b.py": IGNORE})) == ()


def test_a_copy_in_another_file_is_new() -> None:
    [finding] = find(Snapshot({"a.py": IGNORE}, {"a.py": IGNORE, "b.py": IGNORE}))

    assert finding.path == "b.py"


def test_an_ignore_swapped_for_one_in_another_file_is_new() -> None:
    [finding] = find(Snapshot({"a.py": IGNORE, "b.py": ""}, {"a.py": "", "b.py": "z = h()  # type: ignore[arg-type]"}))

    assert finding.path == "b.py"


def test_a_file_that_does_not_parse_is_read_line_by_line() -> None:
    assert found("", 'x = """\ny = 1  # type: ignore\nz\n') == [(Kind.IGNORE, "y = 1  # type: ignore")]


def test_a_cast_in_a_file_that_does_not_parse_is_found_as_text() -> None:
    assert found("", "from typing import cast\nx = cast(int, 1)\ndef (\n") == [(Kind.CAST, "x = cast(int, 1)")]
    assert found("", "x = cast(int, 1)\ndef (\n") == []


def test_other_files_are_not_read_as_python() -> None:
    assert find(Snapshot({}, {"README.md": "# type: ignore\n"})) == ()


def test_loosened_config_is_found() -> None:
    before, after = '[tool.mypy]\nstrict = true\nfiles = ["src"]\n', '[tool.mypy]\nfiles = ["src"]\n'

    [finding] = find(Snapshot({"pyproject.toml": before}, {"pyproject.toml": after}))

    assert str(finding) == "pyproject.toml: config loosened: mypy strict is off"


@given(st.lists(st.sampled_from(["x = 1", IGNORE.strip(), "y = 2  # noqa", "from typing import cast"]), max_size=8))
def test_removing_lines_is_never_a_finding(lines: list[str]) -> None:
    before = "\n".join(lines)

    assert found(before, before) == []
    assert found(before, "\n".join(lines[1:])) == []


FINDINGS = find(Snapshot({}, {"a.py": IGNORE}))


def test_stop_blocks_once_and_tells_claude_to_ask() -> None:
    verdict, record = on_stop(FINDINGS, reported=frozenset(), reasons={})

    assert not verdict.allow
    assert verdict.message == describe(FINDINGS)
    assert "stop and ask the user" in verdict.message
    assert record == {FINDINGS[0].key}
    assert on_stop(FINDINGS, reported=record, reasons={}) == (on_stop((), reported=record, reasons={}))


def test_a_reason_lets_the_stop_through_and_shows_at_push() -> None:
    reasons = {FINDINGS[0].key: "the stub is wrong"}

    assert on_stop(FINDINGS, reported=frozenset(), reasons=reasons)[0].allow
    assert unexplained(FINDINGS, reasons) == ()
    asked = on_push(FINDINGS, reasons=reasons)
    assert asked is not None
    assert "reason: the stub is wrong" in asked


def test_push_asks_without_a_reason_and_is_silent_when_clean() -> None:
    asked = on_push(FINDINGS, reasons={})

    assert asked is not None
    assert "reason:" not in asked
    assert on_push((), reasons={}) is None
