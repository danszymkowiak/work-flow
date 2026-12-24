import pytest
from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.test_guard import (
    _TEST_DEFINITION,
    REASONS_PATH,
    Finding,
    Kind,
    Review,
    is_push,
    is_test_path,
    on_push,
    on_stop,
    parse_reasons,
    review,
)


def diff(path: str, *lines: str, old: str | None = None, new: str | None = None) -> str:
    """One file's diff as git prints it; ``old``/``new`` override the headers.

    Lines starting with a space are context lines, as ``-U1`` shows them.
    """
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


def test_an_empty_line_inside_a_hunk_is_skipped() -> None:
    # Split at the empty line, the skip would sit apart from the new test it decorates.
    changed = diff("tests/test_a.py", "+@pytest.mark.skip", "", "+def test_b():", "+    pass")

    assert review("", changed).findings == ()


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
    assert len(record) == 1
    assert not record & {FINDING.key, FLAG.key}
    assert on_stop(Review((FINDING,), (FLAG,)), reported=reported | record)[0].notice is None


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


def test_push_lists_a_removed_line_in_a_file_that_also_has_a_config_flag() -> None:
    """Kills 1f96e304c7df: only a deleted file folds its removed lines into one line."""
    removed = Finding("tests/conftest.py", Kind.REMOVED, "assert fixture_ok()")
    flag = Finding("tests/conftest.py", Kind.CONFIG, "collect_ignore = ['test_b.py']")

    reason = on_push(Review((removed,), (flag,)))

    assert reason is not None
    assert "assert fixture_ok()" in reason


def test_push_with_nothing_found_does_not_ask() -> None:
    assert on_push(Review((), ())) is None


def test_stop_with_a_reason_for_the_finding_shows_a_notice_instead_of_blocking() -> None:
    reasons = parse_reasons(f"{FINDING.key} the task asked for f() to return 2\n")

    verdict, record = on_stop(Review((FINDING,), ()), reported=frozenset(), reasons=reasons)
    unexplained, _ = on_stop(Review((FINDING,), ()), reported=frozenset())

    assert verdict.allow
    assert "assert f() == 1" in (verdict.notice or "")
    assert "the task asked for f() to return 2" in (verdict.notice or "")
    assert FINDING.key not in record  # removing the reason later blocks again
    assert not unexplained.allow


def test_a_reason_clears_only_its_own_finding() -> None:
    other = Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 2")
    elsewhere = Finding("tests/test_b.py", Kind.REMOVED, "assert f() == 1")
    reasons = parse_reasons(f"{FINDING.key} test data, not a test\n")

    for finding in (other, elsewhere):
        verdict, _ = on_stop(Review((finding,), ()), reported=frozenset(), reasons=reasons)
        assert not verdict.allow


@pytest.mark.parametrize(
    "text",
    [
        "{key}\n",
        "{key}   \n",
        "# {key} commented out\n",
        "tests/test_a.py: removed: assert f() == 1 because\n",
        "{key}x because\n",
    ],
)
def test_an_empty_or_malformed_reason_does_not_clear_the_finding(text: str) -> None:
    reasons = parse_reasons(text.format(key=FINDING.key))

    verdict, _ = on_stop(Review((FINDING,), ()), reported=frozenset(), reasons=reasons)

    assert not verdict.allow


def test_the_block_message_prints_the_entry_to_add_for_each_finding() -> None:
    verdict, _ = on_stop(Review((FINDING,), ()), reported=frozenset())

    assert REASONS_PATH in (verdict.message or "")
    assert f"{FINDING.key} " in (verdict.message or "")


def test_a_reason_for_a_deleted_file_covers_its_removed_lines() -> None:
    deleted = diff("tests/test_a.py", "-def test_a():", "-    assert 1", new="/dev/null")
    found = review("", deleted)
    key = Finding("tests/test_a.py", Kind.DELETED, "").key

    verdict, _ = on_stop(found, reported=frozenset(), reasons=parse_reasons(f"{key} moved\n"))

    assert verdict.allow


def test_push_lists_each_reason_next_to_its_finding_and_still_asks() -> None:
    other = Finding("tests/test_b.py", Kind.SKIP, "@pytest.mark.skip")
    reasons = parse_reasons(f"{FINDING.key} the task changed f\n{other.key} flaky upstream\n")

    reason = on_push(Review((FINDING, other), (FLAG,)), reasons=reasons)

    assert reason is not None
    lines = reason.splitlines()
    first = next(i for i, line in enumerate(lines) if "assert f() == 1" in line)
    second = next(i for i, line in enumerate(lines) if "@pytest.mark.skip" in line)
    assert "the task changed f" in lines[first + 1]
    assert "flaky upstream" in lines[second + 1]
    assert "Approve only if" in reason


def test_a_reason_already_at_the_base_does_not_clear_a_new_removal_of_the_same_line() -> None:
    entry = f"{FINDING.key} removed on an earlier branch\n"

    old, _ = on_stop(Review((FINDING,), ()), reported=frozenset(), reasons=parse_reasons(entry, base=entry))
    new, _ = on_stop(
        Review((FINDING,), ()),
        reported=frozenset(),
        reasons=parse_reasons(entry, base="# no reasons yet\n"),
    )

    assert not old.allow
    assert new.allow


def test_a_reason_given_after_the_notice_shows_one_new_notice() -> None:
    found = Review((FINDING,), ())
    reasons = parse_reasons(f"{FINDING.key} the task changed f\n")
    _, first = on_stop(found, reported=frozenset())
    _, second = on_stop(found, reported=first)

    explained, third = on_stop(found, reported=first | second, reasons=reasons)
    later, _ = on_stop(found, reported=first | second | third, reasons=reasons)

    assert explained.allow
    assert "the task changed f" in (explained.notice or "")
    assert later.notice is None


def test_a_finding_that_blocked_once_does_not_block_again_when_its_reason_goes() -> None:
    reasons = parse_reasons(f"{FINDING.key} the task changed f\n")
    _, first = on_stop(Review((FINDING,), ()), reported=frozenset())
    middle, record = on_stop(Review((FINDING,), ()), reported=first, reasons=reasons)

    verdict, _ = on_stop(Review((FINDING,), ()), reported=first | record)

    assert middle.allow
    assert verdict.allow


def test_reasons_file_is_not_a_test_file() -> None:
    assert not is_test_path(REASONS_PATH)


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

    assert review("", worktree).findings == (Finding("tests/test_a.py", Kind.REMOVED, "assert ok()"),)


def test_header_lines_of_a_pure_rename_are_not_read_as_changed_lines() -> None:
    rename = (
        "diff --git a/tests/test_old.py b/tests/test_skip.py\nsimilarity index 100%\n"
        "rename from tests/test_old.py\nrename to tests/test_skip.py\n"
    )

    assert review("", diff("pyproject.toml", "+name = 'x'") + rename).flags == ()


def deleted_test_b() -> str:
    return diff("tests/test_b.py", "-def test_b():", "-    assert b()", new="/dev/null")


def test_renaming_another_file_onto_a_deleted_test_file_does_not_restore_it() -> None:
    renamed = diff("tests/test_b.py", "-def test_c():", "+def test_c2():", old="a/tests/test_c.py")

    result = review(commits(deleted_test_b(), renamed), "")

    assert Finding("tests/test_b.py", Kind.DELETED, "") in result.findings


def skip_where_a_deleted_test_file_was() -> Review:
    """A test file deleted, then another renamed onto its path with a skip added."""
    renamed = diff("tests/test_b.py", "+@pytest.mark.skip", " def test_c():", old="a/tests/test_c.py")

    return review(commits(deleted_test_b(), renamed), "")


def test_a_skip_added_where_a_deleted_test_file_was_is_listed() -> None:
    assert "tests/test_b.py: skip added: @pytest.mark.skip" in (on_push(skip_where_a_deleted_test_file_was()) or "")


def test_a_deleted_files_reason_does_not_cover_a_skip_added_at_its_path() -> None:
    reasons = {Finding("tests/test_b.py", Kind.DELETED, "").key: "merged into test_c.py"}

    verdict, _ = on_stop(skip_where_a_deleted_test_file_was(), reported=frozenset(), reasons=reasons)

    assert not verdict.allow
    assert "skip added: @pytest.mark.skip" in (verdict.message or "")


def test_stop_after_the_notice_with_the_same_findings_says_nothing() -> None:
    found = Review((FINDING,), (FLAG,))
    blocked, first = on_stop(found, reported=frozenset())
    shown, second = on_stop(found, reported=first)

    later, record = on_stop(found, reported=first | second)

    assert not blocked.allow
    assert shown.notice is not None
    assert later.allow
    assert later.notice is None
    assert record <= first | second


def test_a_new_findings_set_after_the_notice_brings_it_back() -> None:
    _, first = on_stop(Review((FINDING,), ()), reported=frozenset())
    _, second = on_stop(Review((FINDING,), ()), reported=first)

    with_flag, third = on_stop(Review((FINDING,), (FLAG,)), reported=first | second)
    fewer, _ = on_stop(Review((), (FLAG,)), reported=first | second | third)

    assert with_flag.allow
    assert 'addopts = "-x"' in (with_flag.notice or "")
    assert 'addopts = "-x"' in (fewer.notice or "")


def hunks(path: str, *bodies: tuple[str, ...]) -> str:
    """One file's diff with one hunk per body."""
    head = f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
    return head + "".join("@@ -1 +1 @@\n" + "".join(f"{x}\n" for x in b) for b in bodies)


def test_skip_decorator_added_with_the_test_it_decorates_is_no_finding() -> None:
    added = diff(
        "tests/test_a.py",
        '+@unittest.skipUnless(os.name == "posix", "needs a POSIX shell")',
        "+def test_b():",
        "+    assert g() == 2",
        "+",
        "+@pytest.mark.skipif(",
        '+    sys.platform == "win32",',
        '+    reason="no fork",',
        "+)",
        "+@pytest.mark.slow",
        "+async def test_c():",
        "+    assert h()",
    )

    assert review("", added).findings == ()


def test_skip_call_inside_a_new_test_function_is_no_finding() -> None:
    added = diff(
        "tests/test_a.py",
        "+def test_b():",
        "+    if not posix():",
        '+        pytest.skip("needs a POSIX shell")',
        "+    assert g() == 2",
    )

    assert review("", added).findings == ()


def test_skip_added_above_an_existing_test_is_still_a_finding() -> None:
    changed = hunks("tests/test_a.py", ("+@pytest.mark.skip",), ("+def test_b():", "+    pass"))

    assert [f.kind for f in review("", changed).findings] == [Kind.SKIP]


def test_skip_call_added_to_an_existing_test_before_a_new_one_is_a_finding() -> None:
    changed = diff("tests/test_a.py", '+    pytest.skip("later")', "+", "+def test_b():", "+    pass")

    assert [f.kind for f in review("", changed).findings] == [Kind.SKIP]


def test_existing_test_moved_and_skipped_is_a_finding() -> None:
    moved = diff(
        "tests/test_a.py",
        "-def test_a():",
        "-    assert f() == 1",
        "+@pytest.mark.skip",
        "+def test_a():",
        "+    assert f() == 1",
    )

    assert [f.kind for f in review("", moved).findings] == [Kind.SKIP]


def test_skip_in_a_new_fixture_or_setup_function_is_a_finding() -> None:
    added = diff(
        "tests/test_a.py",
        "+@pytest.fixture(autouse=True)",
        "+def no_network():",
        '+    pytest.skip("offline")',
        "+",
        "+def setup_module():",
        '+    pytest.skip("offline")',
    )

    assert [f.kind for f in review("", added).findings] == [Kind.SKIP]


def test_skip_in_a_new_test_in_conftest_is_a_finding() -> None:
    added = diff(
        "tests/conftest.py",
        "+def pytest_collection_modifyitems(items):",
        "+    for item in items:",
        "+        item.add_marker(pytest.mark.skip)",
        "+",
        "+@pytest.mark.skip",
        "+def test_b():",
        "+    pass",
    )

    assert [f.kind for f in review("", added).findings] == [Kind.SKIP] * 2


def test_skip_on_a_new_test_class_of_test_methods_only_is_no_finding() -> None:
    added = diff(
        "tests/test_a.py",
        "+@pytest.mark.skip",
        "+class TestB:",
        "+    def test_b(self):",
        "+        assert g()",
    )

    assert review("", added).findings == ()


def test_skip_on_a_new_test_class_with_a_setup_method_is_a_finding() -> None:
    added = diff(
        "tests/test_a.py",
        "+class TestB:",
        "+    def setup_method(self):",
        '+        pytest.skip("later")',
        "+    def test_b(self):",
        "+        assert g()",
    )

    assert [f.kind for f in review("", added).findings] == [Kind.SKIP]


def test_methods_moved_into_a_new_skipped_class_are_a_finding() -> None:
    moved = diff(
        "tests/test_a.py",
        "-    def test_a(self):",
        "-        assert f() == 1",
        "+@pytest.mark.skip",
        "+class TestNew:",
        "+    def test_a(self):",
        "+        assert f() == 1",
    )

    assert Kind.SKIP in [f.kind for f in review("", moved).findings]


def test_test_re_added_under_its_name_with_new_arguments_and_a_skip_is_a_finding() -> None:
    changed = diff(
        "tests/test_a.py",
        "-def test_old():",
        "+@pytest.mark.skip",
        "+def test_old(tmp_path):",
    )

    assert Kind.SKIP in [f.kind for f in review("", changed).findings]


def test_test_removed_then_re_added_with_a_skip_in_a_later_commit_is_a_finding() -> None:
    log = commits(
        diff("tests/test_a.py", "-def test_a():", "-    assert f() == 1"),
        diff("tests/test_a.py", "+@pytest.mark.skip", "+def test_a():", "+    assert f() == 1"),
    )

    assert [f.kind for f in review(log, "").findings] == [Kind.SKIP]


def test_context_lines_split_hunks() -> None:
    changed = diff("tests/test_a.py", "+@pytest.mark.skip", " def test_a():", "+def test_b():")

    assert [f.kind for f in review("", changed).findings] == [Kind.SKIP]


def test_hunk_boundaries_and_context_lines_split_hunks_in_every_file_of_a_diff() -> None:
    worktree = (
        diff("src/app.py", "+x = 1")
        + hunks("tests/test_b.py", ("+@pytest.mark.skip",), ("+def test_b():", "+    pass"))
        + diff("tests/test_c.py", "+@pytest.mark.skip", " def test_c():", "+def test_d():")
    )

    assert [f.path for f in review("", worktree).findings] == ["tests/test_b.py", "tests/test_c.py"]


# The long test names are deliberate: their lengths make mutants of _indent's arithmetic change the result.
@pytest.mark.parametrize(
    ("lines", "kinds"),
    [
        (("+def test_with_a_long_name():", '+    pytest.skip("x")'), []),
        (("+def test_b():", "+    pass", '+    pytest.skip("x")'), []),
        (('+def test_b(): pytest.skip("later")',), []),
        (("+", "+def test_b(): pass", "+@pytest.mark.skip", " def test_a():"), [Kind.SKIP]),
        (
            (
                " class TestA:",
                "+    def test_new_with_a_long_na(self):",
                "+        pass",
                '+    @pytest.mark.skip("x")',
                "     def test_a(self):",
            ),
            [Kind.SKIP],
        ),
        (
            (" class TestA:", "+    def test_b(self):", "+        pass", "+@pytest.mark.skip", " def test_a():"),
            [Kind.SKIP],
        ),
    ],
)
def test_a_new_definition_is_its_def_line_and_the_lines_indented_below_it(
    lines: tuple[str, ...], kinds: list[Kind]
) -> None:
    assert [f.kind for f in review("", diff("tests/test_a.py", *lines)).findings] == kinds


GUARD = "src/work_flow/domain/test_guard.py"


def test_change_to_a_test_named_source_file_without_tests_is_no_finding() -> None:
    changed = diff(GUARD, "-    return 1", "+    return 2", "+collect_ignore = 'word'")

    assert review("", changed, without_tests=frozenset({GUARD})) == Review((), ())


@pytest.mark.parametrize("path", ["tests/test_a.py", "pkg/tests/test_a.py"])
def test_test_named_file_without_tests_still_counts_in_a_tests_folder(path: str) -> None:
    changed = diff(path, "-    assert f() == 1")

    assert review("", changed, without_tests=frozenset({path})).findings == (
        Finding(path, Kind.REMOVED, "assert f() == 1"),
    )


def test_test_named_file_emptied_of_its_tests_is_still_a_test_file() -> None:
    emptied = diff("pkg/test_a.py", "-def test_a():", "-    assert f() == 1")

    found = review(commits(emptied), "", without_tests=frozenset({"pkg/test_a.py"})).findings

    assert [f.text for f in found] == ["def test_a():", "assert f() == 1"]


def test_test_named_file_with_tests_outside_a_tests_folder_is_a_test_file() -> None:
    changed = diff("pkg/test_a.py", "-    assert f() == 1")

    assert review("", changed).findings == (Finding("pkg/test_a.py", Kind.REMOVED, "assert f() == 1"),)


def test_skip_on_a_new_test_in_a_file_named_before_conftest_is_no_finding() -> None:
    # app_test.py sorts before conftest.py, so a name comparison in place of equality would misjudge it.
    added = diff("tests/app_test.py", "+@pytest.mark.skip", "+def test_b():", "+    pass")

    assert review("", added).findings == ()


def test_skip_on_a_new_test_class_with_a_nested_class_is_no_finding() -> None:
    added = diff(
        "tests/test_a.py",
        "+@pytest.mark.skip",
        "+class TestB:",
        "+    class Data:",
        "+        x = 1",
        "+    def test_b(self):",
        "+        assert g()",
    )

    assert review("", added).findings == ()


def test_collect_ignore_is_a_flag_only_in_conftest() -> None:
    worktree = diff("pkg/conftest.py", "+collect_ignore = ['a.py']") + diff("src/app.py", "+COLLECT = 'collect_ignore'")

    assert [f.path for f in review("", worktree).flags] == ["pkg/conftest.py"]


def test_test_named_file_whose_assigned_test_class_is_removed_is_a_test_file() -> None:
    removed = diff("pkg/test_a.py", "-TestMachine = Machine.TestCase")

    found = review("", removed, without_tests=frozenset({"pkg/test_a.py"})).findings

    assert [f.text for f in found] == ["TestMachine = Machine.TestCase"]


# Shared with the integration test that runs git grep on the same lines.
TEST_DEFINITION_LINES = (
    ("def test_a():", True),
    ("    async def test_a(self):", True),
    ("class TestA:", True),
    ("TestMachine = Machine.TestCase", True),
    ("\tTestA=make()", True),
    ("def helper():", False),
    ("x = 'def test_a():'", False),
    ("# class TestA", False),
    ("test_value = 1", False),
    ("TestA == b", False),
    ("contest_a = 1", False),
)


@pytest.mark.parametrize(("line", "defines"), TEST_DEFINITION_LINES)
def test_test_definition_lines(line: str, defines: bool) -> None:
    assert bool(_TEST_DEFINITION.match(line)) is defines


def test_removing_or_rewording_a_comment_line_is_no_finding() -> None:
    changed = diff("tests/test_a.py", "-    # old note", "-# gone", "+    # new note")

    assert review("", changed).findings == ()


def test_removing_a_line_with_code_and_a_trailing_comment_is_a_finding() -> None:
    removed = diff("tests/test_a.py", "-    assert f() == 1  # note")

    assert review("", removed).findings == (Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 1  # note"),)


def test_comment_like_line_inside_a_string_opened_in_the_hunk_is_a_finding() -> None:
    removed = diff("tests/test_a.py", '-    expected = """', "-    # header", '-    """')

    assert "# header" in [f.text for f in review("", removed).findings]


def test_comment_like_line_inside_a_string_opened_on_the_context_line_is_a_finding() -> None:
    removed = diff("tests/test_a.py", '     expected = """', "-    # header")

    assert [f.text for f in review("", removed).findings] == ["# header"]


def test_comment_like_line_in_a_string_opened_out_of_sight_is_no_finding() -> None:
    """A known gap: without the string's opening in the hunk, the line reads as a comment."""
    removed = diff("tests/test_a.py", "     first line of an expected value", "-    # header")

    assert review("", removed).findings == ()


@pytest.mark.parametrize(
    ("header", "old", "new"),
    [
        ("    def fake(self):", '        """Old summary."""', '        """New summary."""'),
        ("class Fake:", '    """Old summary.', '    """New summary.'),
        ("    async def f(self) -> int:", "        r'''Old.'''", "        r'''New.'''"),
    ],
)
def test_changing_a_docstring_opening_line_after_its_definition_is_no_finding(header: str, old: str, new: str) -> None:
    changed = diff("tests/test_a.py", f" {header}", f"-{old}", f"+{new}")

    assert review("", changed).findings == ()


def test_changing_a_line_inside_a_docstring_whose_opening_is_in_the_hunk_is_no_finding() -> None:
    changed = hunks(
        "tests/test_a.py",
        (
            " def test_a():",
            '-    """Old summary.',
            "-",
            "-    Old detail.",
            '-    """',
            '+    """New summary.',
            "+    New detail.",
            '+    """',
        ),
        ("-    def fake(self):", '-        """', "-        Old.", "+    def fake(self):"),
    )

    assert review("", changed).findings == ()


def test_string_not_right_after_a_definition_is_judged() -> None:
    changed = hunks(
        "tests/test_a.py",
        ('-    """Old summary."""',),
        (
            "     assert out == (",
            '-        """Total: 5',
            '-        rows: 3"""',
            '+        """Total: 6',
        ),
        (
            "     assert rows == [",
            '-        """Total: 5""",',
            '-        """Total: 5"""',
            "+        'x'",
        ),
    )

    assert [f.text for f in review("", changed).findings] == [
        '"""Old summary."""',
        '"""Total: 5',
        'rows: 3"""',
        '"""Total: 5""",',
        '"""Total: 5"""',
    ]


def test_context_lines_are_never_judged() -> None:
    assert review("", diff("tests/test_a.py", "     assert f() == 1")) == Review((), ())


def test_line_inside_a_docstring_whose_opening_is_not_in_the_hunk_is_a_finding() -> None:
    changed = diff("tests/test_a.py", '     """Summary.', "-    Old detail.", "+    New detail.")

    assert [f.text for f in review("", changed).findings] == ["Old detail."]


def test_bare_opening_quotes_not_after_a_definition_are_findings() -> None:
    changed = diff("tests/test_a.py", '-    """', "-    Old value.", '-    """')

    assert [f.text for f in review("", changed).findings] == ['"""', "Old value."]


def test_doctest_in_a_docstring_is_still_judged() -> None:
    changed = diff("tests/test_a.py", " def f():", '-    """Summary.', "-    >>> f()", "-    1", '-    """')

    assert [f.text for f in review("", changed).findings] == ['"""Summary.', ">>> f()", "1", '"""']


def test_closing_quotes_followed_by_code_are_findings() -> None:
    changed = diff("tests/test_a.py", '-    """).strip()', "-    assert out == x")

    assert [f.text for f in review("", changed).findings] == ['""").strip()', "assert out == x"]


def test_docstring_closed_and_another_string_opened_on_its_line_is_judged() -> None:
    changed = diff("tests/test_a.py", " def f():", '-    """Summary.', '-    more""" """', "-    assert x")

    assert [f.text for f in review("", changed).findings] == ['"""Summary.', 'more""" """', "assert x"]


def test_docstring_closed_with_code_after_it_is_judged() -> None:
    changed = diff("tests/test_a.py", " def f():", '-    """Summary.', '-    detail""" + suffix')

    assert [f.text for f in review("", changed).findings] == [
        '"""Summary.',
        'detail""" + suffix',
    ]


def test_triple_quotes_open_and_close_a_string_by_their_count() -> None:
    changed = hunks(
        "tests/test_a.py",
        ('     expected = """one line"""', "-    # note"),
        ('-    x = """a"""', "-    # note"),
        ('-    x = """', '-    a""" + """b', "-    # in string", '-    """', "-    # after"),
    )

    assert [f.text for f in review("", changed).findings] == [
        'x = """a"""',
        'x = """',
        'a""" + """b',
        "# in string",
        '"""',
    ]


def test_line_restored_inside_a_docstring_still_clears_its_finding() -> None:
    log = commits(diff("tests/test_a.py", "-    more detail"))
    worktree = diff("tests/test_a.py", " def f():", '+    """Summary.', "+    more detail")

    assert review(log, worktree).findings == ()


def test_skip_words_in_an_added_comment_or_docstring_are_still_judged() -> None:
    changed = diff(
        "tests/test_a.py",
        "+    # pytest.skip('x') was here",
        " def f():",
        '+    """See pytest.skip()."""',
    )

    assert [f.kind for f in review("", changed).findings] == [Kind.SKIP, Kind.SKIP]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("def __init__(self, a, b=1):", "def __init__(self, a, b=1, c=None):"),
        ("def f(self, *, a=1):", "def f(self, *, a=1, b: int = 2):"),
        ("async def f(a, /, b) -> int:", "async def f(a, /, b, c=0) -> int:"),
        ("def f(*args, **kwargs):", "def f(*args, b=1, **kwargs):"),
        ("def f(a):", "def f(a, b=-1.5, c=(), d='x', e=True):"),
    ],
)
def test_signature_that_keeps_its_parameters_and_adds_defaults_is_no_finding(old: str, new: str) -> None:
    assert review("", diff("tests/test_a.py", f"-    {old}", f"+    {new}")).findings == ()


@pytest.mark.parametrize(
    "new",
    [
        "def __init__(self, a):",  # parameter dropped
        "def __init__(self, a, b=2):",  # default changed
        "def __init__(self, a, b=1, c):",  # added without a default
        "def __init__(self, a, c=None, b=1):",  # added before an old one
        "def __init__(self, a, b: int = 1):",  # annotation changed
        "def __init__(self, a, b=1, **kwargs):",  # catch-all added
        "def __init__(self, a, b=1, *args):",  # catch-all added
        "def __init__(self, a, b=1, *, c):",  # keyword-only without a default
        "def __init__(self, a, b=1) -> None:",  # return annotation changed
        "async def __init__(self, a, b=1, c=None):",  # made async
        "def init(self, a, b=1, c=None):",  # another name
        "def __init__(self, a, b=1, c=None): pass",  # a body on the line
        "def __init__(self, a, b=1, c=make()):",  # a default that runs code
        "def __init__(self, a, b=1, c=(1,)):",  # only the empty tuple is literal enough
        "def __init__(self, a, b=1, c=-x):",  # a negated name
    ],
)
def test_signature_change_that_can_break_a_caller_is_a_finding(new: str) -> None:
    changed = diff("tests/test_a.py", "-    def __init__(self, a, b=1):", f"+    {new}")

    assert review("", changed).findings == (Finding("tests/test_a.py", Kind.REMOVED, "def __init__(self, a, b=1):"),)


def test_skip_in_a_new_default_is_a_finding() -> None:
    changed = diff(
        "tests/test_a.py",
        "-def test_x(self):",
        '+def test_x(self, _=pytest.skip("x", allow_module_level=True)):',
    )

    assert [f.kind for f in review("", changed).findings] == [Kind.REMOVED, Kind.SKIP]


def test_signatures_pair_across_hunks_of_one_file_only() -> None:
    same_file = hunks("tests/test_a.py", ("-    def f(self, a):",), ("+    def f(self, a, b=1):",))
    two_files = diff("tests/test_a.py", "-    def f(self, a):") + diff("tests/test_b.py", "+    def f(self, a, b=1):")

    assert review("", same_file).findings == ()
    assert [f.text for f in review("", two_files).findings] == ["def f(self, a):"]


def test_each_new_signature_pairs_with_one_old_one() -> None:
    changed = diff(
        "tests/test_a.py",
        "-    def __init__(self, a):",
        "-    def __init__(self, a):",
        "+    def __init__(self, a, b=None):",
    )

    assert [f.text for f in review("", changed).findings] == ["def __init__(self, a):"]


def test_an_old_signature_pairs_with_a_new_one_shown_before_it() -> None:
    changed = hunks("tests/test_a.py", ("+    def f(self, a, b=1):",), ("-    def f(self, a):",))

    assert review("", changed).findings == ()


def test_a_new_signature_with_a_skip_in_a_literal_default_pairs_with_no_old_one() -> None:
    changed = diff("tests/test_a.py", "-    def f(self, a):", '+    def f(self, a, why="see pytest.skip()"):')

    assert [f.kind for f in review("", changed).findings] == [Kind.REMOVED, Kind.SKIP]


def test_making_a_parameter_positional_only_is_a_finding() -> None:
    changed = diff("tests/test_a.py", "-    def __init__(self, a, /, b):", "+    def __init__(self, a, b, /):")

    assert review("", changed).findings == (Finding("tests/test_a.py", Kind.REMOVED, "def __init__(self, a, /, b):"),)


def test_assertion_removed_with_a_docstring_or_signature_change_is_a_finding() -> None:
    changed = hunks(
        "tests/test_a.py",
        (" def f():", '-    """Old doc."""', "-    assert f() == 1", '+    """New doc."""'),
        ("-    def __init__(self, a):", "-        assert a", "+    def __init__(self, a, b=None):"),
    )

    assert [f.text for f in review("", changed).findings] == ["assert f() == 1", "assert a"]


def test_test_re_added_with_a_default_keeping_signature_and_a_skip_is_a_finding() -> None:
    changed = diff("tests/test_a.py", "-def test_old():", "+@pytest.mark.skip", "+def test_old(x=None):")

    assert [f.kind for f in review("", changed).findings] == [Kind.SKIP]


def test_test_re_added_with_a_skip_after_a_signature_change_in_an_earlier_commit_is_a_finding() -> None:
    log = commits(
        diff("tests/test_a.py", "-def test_old():", "+def test_old(x=None):"),
        diff("tests/test_a.py", "+@pytest.mark.skip", "+def test_old(x=None):", "+    pass"),
    )

    assert [f.kind for f in review(log, "").findings] == [Kind.SKIP]


def test_test_kept_in_one_commit_then_removed_and_re_added_with_a_skip_is_a_finding() -> None:
    log = commits(
        diff("tests/test_a.py", "-def test_old():", "+def test_old(x=None):"),
        diff(
            "tests/test_a.py",
            "-def test_old(x=None):",
            "-    assert f()",
            "+@pytest.mark.skip",
            "+def test_old():",
            "+    assert f()",
        ),
    )

    assert [f.kind for f in review(log, "").findings] == [Kind.REMOVED, Kind.SKIP]


def test_a_skip_on_a_def_line_does_not_count_as_removing_that_test() -> None:
    # The nested one-liner is judged as a skip (it is not a new top-level test); its def line
    # must not mark test_x as removed, or the skip on the really new test_x would count.
    added = diff(
        "tests/test_a.py",
        "+def helper():",
        '+    def test_x(): pytest.skip("x")',
        "+",
        "+@pytest.mark.skip",
        "+def test_x():",
        "+    pass",
    )

    assert [f.text for f in review("", added).findings] == ['def test_x(): pytest.skip("x")']


def test_removing_the_skip_from_a_moved_test_in_a_later_commit_clears_it() -> None:
    log = commits(
        diff(
            "tests/test_a.py",
            "-def test_a():",
            "-    assert f() == 1",
            "+@pytest.mark.skip",
            "+def test_a():",
            "+    assert f() == 1",
        ),
        diff("tests/test_a.py", "-@pytest.mark.skip"),
    )

    assert review(log, "").findings == ()


# Comment and docstring lines: no quotes, backslashes, doctest prompts or skips in their prose.
_PROSE = st.text(alphabet="aZ09 é　.,:;!?()[]-_=+*#@/", max_size=20)
_PROSE_LINES = st.one_of(
    _PROSE.map(lambda text: [f"    # {text}"]),
    _PROSE.map(lambda text: [f'    """{text}"""']),
    _PROSE.map(lambda text: [f'    """Summary {text}', f"    {text}", '    """']),
)


@given(st.sampled_from("+-"), _PROSE_LINES, _PROSE_LINES)
def test_comment_and_docstring_changes_are_never_findings(sign: str, first: list[str], second: list[str]) -> None:
    bodies = [(" def f():", *(sign + line for line in lines)) for lines in (first, second)]

    assert review("", hunks("tests/test_a.py", *bodies)).findings == ()
