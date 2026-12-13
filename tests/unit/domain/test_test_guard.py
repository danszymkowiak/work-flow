from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.test_guard import (
    Finding,
    Kind,
    Review,
    is_push,
    is_test_path,
    on_push,
    on_stop,
    review,
)


def diff(path: str, *lines: str, old: str | None = None, new: str | None = None) -> str:
    """One file's diff as ``git diff -U0`` prints it; ``old``/``new`` override the headers."""
    old = f"a/{path}" if old is None else old
    new = f"b/{path}" if new is None else new
    body = "\n".join(lines)
    return f"diff --git a/{path} b/{path}\n--- {old}\n+++ {new}\n@@ -1 +1 @@ def f():\n{body}\n"


def commits(*diffs: str) -> str:
    """A ``git log -p --format=%x00`` stream with one commit per diff."""
    return "".join(f"\x00\n\n{d}" for d in diffs)


def test_changed_expected_value_is_a_finding() -> None:
    result = review("", diff("tests/test_a.py", "-    assert f() == 1", "+    assert f() == 2"))

    assert result.findings == (Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 1"),)


def test_inserting_a_new_test_function_is_no_finding() -> None:
    added = diff("tests/test_a.py", "+", "+", "+def test_b():", "+    assert g() == 2")

    assert review("", added) == Review((), ())


def test_blank_and_import_lines_may_be_removed() -> None:
    removed = diff("tests/test_a.py", "-", "-import os", "-from x import y", "-   ")

    assert review("", removed).findings == ()


def test_non_test_files_are_ignored() -> None:
    assert review("", diff("src/a.py", "-x = 1")) == Review((), ())


def test_test_committed_earlier_on_the_branch_and_weakened_later_is_found() -> None:
    log = commits(
        diff("tests/test_a.py", "+def test_a():", "+    assert f() == 1", old="/dev/null"),
        diff("tests/test_a.py", "-    assert f() == 1", "+    assert f() == 2"),
    )

    assert [f.text for f in review(log, "").findings] == ["assert f() == 1"]


def test_restoring_a_removed_line_later_clears_the_finding() -> None:
    log = commits(diff("tests/test_a.py", "-    assert f() == 1"))
    worktree = diff("tests/test_a.py", "+    assert f() == 1")

    assert review(log, worktree).findings == ()


def test_moving_a_line_within_one_change_is_no_finding() -> None:
    moved = diff("tests/test_a.py", "+    assert f() == 1", "-    assert f() == 1")

    assert review("", moved).findings == ()


def test_line_added_then_removed_on_the_branch_is_a_finding() -> None:
    log = commits(diff("tests/test_a.py", "+    assert f() == 1"))

    assert review(log, diff("tests/test_a.py", "-    assert f() == 1")).findings != ()


def test_added_skips_and_xfails_are_findings() -> None:
    skips = [
        "+@pytest.mark.skip(reason='x')",
        "+@pytest.mark.skipif(True, reason='x')",
        "+@pytest.mark.xfail",
        "+    pytest.skip('later')",
        "+    pytest.xfail('later')",
        "+@unittest.skip('x')",
    ]
    result = review("", diff("tests/test_a.py", *skips))

    assert [f.kind for f in result.findings] == [Kind.SKIP] * len(skips)


def test_deleted_test_file_is_one_finding() -> None:
    deleted = diff("tests/test_a.py", "-def test_a():", "-    assert 1", new="/dev/null")

    found = review("", deleted).findings

    assert Finding("tests/test_a.py", Kind.DELETED, "") in found
    assert {f.kind for f in found} == {Kind.DELETED, Kind.REMOVED}


def test_deleted_then_recreated_file_is_no_deletion() -> None:
    log = commits(diff("tests/test_a.py", "-x", new="/dev/null"))
    worktree = diff("tests/test_a.py", "+x", old="/dev/null")

    assert review(log, worktree).findings == ()


def test_path_with_a_space_and_quoted_path_are_read_from_the_headers() -> None:
    spaced = diff("tests/sp ace.py", "-x", old="a/tests/sp ace.py\t", new="/dev/null")
    quoted = diff('tests/q"t.py', "-y", old='"a/tests/q\\"t.py"', new='"b/tests/q\\"t.py"')

    paths = {f.path for f in review("", spaced + quoted).findings}

    assert paths == {"tests/sp ace.py", 'tests/q"t.py'}


def test_lines_that_look_like_headers_inside_a_hunk_are_lines() -> None:
    result = review("", diff("tests/test_a.py", "--- a/other.py", "+++ b/other.py"))

    assert result.findings == (Finding("tests/test_a.py", Kind.REMOVED, "-- a/other.py"),)


def test_config_changes_that_deselect_tests_are_flags_only() -> None:
    changes = (
        diff("pyproject.toml", '+addopts = "-k not slow"', "+name = 'x'")
        + diff("setup.cfg", "-fail_under = 90", "+fail_under = 10")
        + diff("scripts/check.sh", "+pytest --deselect tests/test_a.py::test_a")
        + diff("tests/conftest.py", "+collect_ignore = ['test_b.py']")
    )

    result = review("", changes)

    assert [f.path for f in result.flags] == [
        "pyproject.toml",
        "setup.cfg",
        "setup.cfg",
        "scripts/check.sh",
        "tests/conftest.py",
    ]
    assert all(f.kind is Kind.CONFIG for f in result.flags)
    assert result.findings == ()


def test_findings_are_listed_once() -> None:
    weakened = diff("tests/test_a.py", "-    assert f() == 1")

    assert len(review(commits(weakened), weakened).findings) == 1


@given(st.text(alphabet=st.characters(blacklist_categories=["Cs"]), max_size=40))
def test_review_never_fails_on_odd_text(text: str) -> None:
    review(text, text)


def test_test_paths() -> None:
    assert is_test_path("tests/a.json")
    assert is_test_path("pkg/test_a.py")
    assert is_test_path("a_test.py")
    assert is_test_path("conftest.py")
    assert not is_test_path("src/testing.py")
    assert not is_test_path("pyproject.toml")


FINDING = Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 1")
FLAG = Finding("pyproject.toml", Kind.CONFIG, 'addopts = "-x"')


def test_stop_blocks_on_a_new_finding_and_records_it() -> None:
    verdict, record = on_stop(Review((FINDING,), (FLAG,)), reported=frozenset())

    assert not verdict.allow
    assert "assert f() == 1" in (verdict.message or "")
    assert "restore these lines" in (verdict.message or "")
    assert record == frozenset({FINDING.key})


def test_stop_only_flags_findings_already_reported() -> None:
    reported = frozenset({FINDING.key})
    verdict, record = on_stop(Review((FINDING,), (FLAG,)), reported=reported)

    assert verdict.allow
    assert "assert f() == 1" in (verdict.notice or "")
    assert 'addopts = "-x"' in (verdict.notice or "")
    assert record == frozenset()


def test_stop_right_after_a_blocked_stop_still_blocks_on_a_new_finding() -> None:
    verdict, record = on_stop(Review((FINDING,), ()), reported=frozenset())

    assert not verdict.allow
    assert record == frozenset({FINDING.key})


def test_stop_with_nothing_found_says_nothing() -> None:
    verdict, _ = on_stop(Review((), ()), reported=frozenset())

    assert verdict.allow
    assert verdict.notice is None


def test_push_with_findings_or_flags_asks_with_them() -> None:
    reason = on_push(Review((FINDING,), (FLAG,)))

    assert reason is not None
    assert "tests/test_a.py" in reason
    assert "pyproject.toml" in reason


def test_push_with_nothing_found_does_not_ask() -> None:
    assert on_push(Review((), ())) is None


def test_finding_keys_differ_by_text() -> None:
    other = Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 2")

    assert FINDING.key != other.key
    assert FINDING.key == Finding(FINDING.path, FINDING.kind, FINDING.text).key


def test_push_commands() -> None:
    assert is_push("git push")
    assert is_push("cd x && git -C repo push -u origin main")
    assert not is_push("git status && echo push")
    assert not is_push("ls")


def test_badly_quoted_path_is_read_as_is() -> None:
    broken = diff("tests/x.py", "-y", old='"a/tests/x\\"', new='"b/tests/x\\"')

    assert [f.path for f in review("", broken).findings] == ["tests/x\\"]


def test_deleting_a_test_file_and_recreating_a_stub_is_found() -> None:
    log = commits(
        diff("tests/test_a.py", "-def test_a():", "-    assert f() == 1", new="/dev/null"),
        diff("tests/test_a.py", "+def test_b():", "+    pass", old="/dev/null"),
    )

    found = review(log, "").findings

    assert Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 1") in found


def test_deleted_file_is_listed_once_not_line_by_line() -> None:
    deleted = diff("tests/test_a.py", "-def test_a():", "-    assert 1", new="/dev/null")

    reason = on_push(review("", deleted))

    assert reason is not None
    assert "file deleted" in reason
    assert "assert 1" not in reason


def test_removing_a_skip_added_on_the_branch_clears_it_and_is_no_finding() -> None:
    log = commits(diff("tests/test_a.py", "+@pytest.mark.skip"))

    assert review(log, diff("tests/test_a.py", "-@pytest.mark.skip")).findings == ()


def test_removing_an_existing_skip_is_no_finding() -> None:
    assert review("", diff("tests/test_a.py", "-@pytest.mark.skip")).findings == ()


def test_a_tests_folder_below_the_root_holds_tests() -> None:
    assert is_test_path("pkg/tests/helpers.py")


def test_skip_words_outside_config_files_are_no_flag() -> None:
    worktree = diff("docs/notes.md", "+addopts can skip tests") + diff("src/app.py", "+skip = 1")

    assert review("", worktree).flags == ()


def test_one_of_two_identical_removed_lines_restored_is_still_a_finding() -> None:
    worktree = diff("tests/test_a.py", "-    assert ok()", "-    assert ok()", "+    assert ok()")

    assert review("", worktree).findings == (
        Finding("tests/test_a.py", Kind.REMOVED, "assert ok()"),
    )


def test_header_lines_of_a_pure_rename_are_not_read_as_changed_lines() -> None:
    rename = (
        "diff --git a/tests/test_old.py b/tests/test_skip.py\nsimilarity index 100%\n"
        "rename from tests/test_old.py\nrename to tests/test_skip.py\n"
    )

    assert review("", diff("pyproject.toml", "+name = 'x'") + rename).flags == ()


def test_renaming_another_file_onto_a_deleted_test_file_does_not_restore_it() -> None:
    deleted = diff("tests/test_b.py", "-def test_b():", "-    assert b()", new="/dev/null")
    renamed = diff("tests/test_b.py", "-def test_c():", "+def test_c2():", old="a/tests/test_c.py")

    result = review(commits(deleted, renamed), "")

    assert Finding("tests/test_b.py", Kind.DELETED, "") in result.findings
