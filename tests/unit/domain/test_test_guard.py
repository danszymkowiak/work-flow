from hypothesis import assume, given
from hypothesis import strategies as st

from work_flow.domain.test_guard import (
    OVERRIDE_PATH,
    Verdict,
    changes_for,
    decide,
    is_pure_addition,
    is_test_path,
)


def test_test_paths() -> None:
    assert is_test_path("tests/unit/test_x.py")
    assert is_test_path("pkg/tests/helpers.py")
    assert is_test_path("src/test_thing.py")
    assert is_test_path("src/thing_test.py")
    assert not is_test_path("src/thing.py")
    assert not is_test_path("src/testing.py")
    assert not is_test_path("src/test_thing.txt")


def test_adding_lines_is_a_pure_addition() -> None:
    assert is_pure_addition("a\nb\n", "a\nnew\nb\nmore\n")


def test_changing_or_removing_a_line_is_not() -> None:
    assert not is_pure_addition("a\nb\n", "a\nB\n")
    assert not is_pure_addition("a\nb\n", "a\n")


def test_reordering_lines_is_not_a_pure_addition() -> None:
    assert not is_pure_addition("a\nb\n", "b\na\n")


lines = st.lists(st.text(alphabet="abc ", max_size=3), max_size=6)


@given(lines, lines)
def test_inserting_lines_anywhere_is_always_a_pure_addition(
    old: list[str], extra: list[str]
) -> None:
    middle = len(old) // 2
    new = old[:middle] + extra + old[middle:]

    assert is_pure_addition("\n".join(old), "\n".join(new))


@given(lines)
def test_dropping_a_line_is_never_a_pure_addition(old: list[str]) -> None:
    before, after = "\n".join(old), "\n".join(old[1:])
    assume(before.splitlines() != after.splitlines())

    assert not is_pure_addition(before, after)


def test_changes_for_edit() -> None:
    edit = {"old_string": "a", "new_string": "ab"}

    assert changes_for("Edit", edit, None) == [("a", "ab")]


def test_changes_for_multiedit() -> None:
    edits = {
        "edits": [{"old_string": "a", "new_string": "b"}, {"old_string": "c", "new_string": ""}]
    }

    assert changes_for("MultiEdit", edits, None) == [("a", "b"), ("c", "")]


def test_changes_for_write_compares_with_the_current_file() -> None:
    assert changes_for("Write", {"content": "new"}, "old") == [("old", "new")]
    assert changes_for("Write", {"content": "new"}, None) == [("", "new")]


def test_changes_for_other_tools_or_bad_input_is_none() -> None:
    assert changes_for("Read", {}, None) is None
    assert changes_for("Edit", {"old_string": 1}, None) is None
    assert changes_for("MultiEdit", {"edits": "x"}, None) is None
    assert changes_for("MultiEdit", {"edits": [1]}, None) is None
    assert changes_for("Write", {}, None) is None


def test_non_test_file_is_allowed() -> None:
    assert decide("src/a.py", on_base=True, override=False, additions_only=False) == Verdict(
        allow=True
    )


def test_override_allows() -> None:
    assert decide("tests/t.py", on_base=True, override=True, additions_only=False).allow


def test_unknown_base_allows_with_a_warning() -> None:
    verdict = decide("tests/t.py", on_base=None, override=False, additions_only=False)

    assert verdict.allow
    assert verdict.message is not None


def test_new_test_file_is_allowed() -> None:
    assert decide("tests/t.py", on_base=False, override=False, additions_only=False).allow


def test_additions_to_a_base_test_are_allowed() -> None:
    assert decide("tests/t.py", on_base=True, override=False, additions_only=True).allow


def test_changing_a_base_test_is_blocked_with_the_override_explained() -> None:
    verdict = decide("tests/t.py", on_base=True, override=False, additions_only=False)

    assert not verdict.allow
    assert verdict.message is not None
    assert OVERRIDE_PATH in verdict.message
