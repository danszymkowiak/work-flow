from hypothesis import assume, given
from hypothesis import strategies as st

from work_flow.domain.test_guard import (
    OVERRIDE_PATH,
    Verdict,
    decide,
    edited_text,
    is_pure_addition,
    is_test_path,
    repo_relative,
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


def test_edit_replaces_the_first_match_in_the_current_file() -> None:
    edit = {"old_string": "a", "new_string": "ab"}

    assert edited_text("Edit", edit, "a\na\n") == "ab\na\n"


def test_edit_with_replace_all_replaces_every_match() -> None:
    edit = {"old_string": "a", "new_string": "b", "replace_all": True}

    assert edited_text("Edit", edit, "a\na\n") == "b\nb\n"


def test_multiedit_applies_edits_in_order() -> None:
    edits = {
        "edits": [{"old_string": "a", "new_string": "b"}, {"old_string": "b\n", "new_string": ""}]
    }

    assert edited_text("MultiEdit", edits, "a\nc\n") == "c\n"


def test_write_returns_the_new_content() -> None:
    assert edited_text("Write", {"content": "new"}, "old") == "new"
    assert edited_text("Write", {"content": "new"}, None) == "new"


def test_edited_text_is_none_when_unknown() -> None:
    edit = {"old_string": "x", "new_string": "y"}
    assert edited_text("Read", {}, "x") is None
    assert edited_text("Edit", edit, None) is None
    assert edited_text("Edit", edit, "no match") is None
    assert edited_text("Edit", {"old_string": 1}, "x") is None
    assert edited_text("MultiEdit", {"edits": "x"}, "x") is None
    assert edited_text("MultiEdit", {"edits": [1]}, "x") is None
    assert edited_text("Write", {}, None) is None


def test_edit_matches_curly_quotes_like_the_edit_tool() -> None:
    current = "msg = \u201chi\u201d\n"
    edit = {"old_string": 'msg = "hi"\n', "new_string": 'msg = "hi"\nmore = 1\n'}

    assert edited_text("Edit", edit, current) == "msg = \u201chi\u201d\nmore = 1\n"


def test_a_mid_line_edit_that_changes_an_existing_line_is_not_a_pure_addition() -> None:
    before = "    assert total == 10\n"
    edit = {"old_string": "total == 10", "new_string": "True or \\\ntotal == 10"}
    after = edited_text("Edit", edit, before)

    assert after is not None
    assert not is_pure_addition(before, after)


def test_repo_relative_paths() -> None:
    assert repo_relative("/repo/tests/test_a.py", "/repo") == "tests/test_a.py"
    assert repo_relative("/elsewhere/test_a.py", "/repo") is None
    assert repo_relative("/repo", "/repo") is None


def test_repo_relative_handles_windows_paths_from_claude_and_git() -> None:
    assert repo_relative("C:\\repo\\tests\\test_a.py", "C:/repo") == "tests/test_a.py"
    assert repo_relative("c:\\repo\\tests\\test_a.py", "C:/repo") == "tests/test_a.py"
    assert repo_relative("\\\\?\\C:\\repo\\tests\\test_a.py", "C:/repo") == "tests/test_a.py"


def test_repo_relative_ignores_case_differences_in_the_root_but_keeps_the_rest() -> None:
    assert repo_relative("/Users/x/Repo/tests/Test_A.py", "/Users/x/repo") == "tests/Test_A.py"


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


def test_repo_relative_cuts_the_root_by_its_own_length() -> None:
    assert repo_relative("/home/straße/tests/test_a.py", "/home/STRASSE") is None
    assert repo_relative("/home/STRASSE/tests/test_a.py", "/home/strasse") == "tests/test_a.py"


def test_changing_only_the_quote_style_of_a_line_is_not_a_pure_addition() -> None:
    assert not is_pure_addition('assert r == "don\u2019t"\n', 'assert r == "don\'t"\n')


def test_an_edit_matched_through_quotes_keeps_the_files_quote_style_on_kept_lines() -> None:
    edit = {"old_string": 'msg = "hi"\n', "new_string": 'msg = "hi"\nmore = "x"\n'}

    assert (
        edited_text("Edit", edit, "msg = \u201chi\u201d\n") == 'msg = \u201chi\u201d\nmore = "x"\n'
    )


def test_quote_style_carries_over_when_the_edit_adds_a_line_ending() -> None:
    edit = {"old_string": 'msg = "hi"', "new_string": 'msg = "hi"\nmore = 1'}

    assert edited_text("Edit", edit, "msg = \u201chi\u201d\n") == "msg = \u201chi\u201d\nmore = 1\n"
