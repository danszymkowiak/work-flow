import os
import subprocess
from pathlib import Path

import pytest

from tests.unit.domain.test_test_guard import TEST_DEFINITION_LINES
from work_flow.domain.test_guard import REASONS_PATH, TEST_DEFINITION, Finding, Kind, review
from work_flow.io.git import GitBranch, GitHistory
from work_flow.io.process import find_git
from work_flow.workflows.guard_tests import guard_push, guard_stop

pytestmark = pytest.mark.integration

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
TEST = "def test_a():\n    assert f() == 1\n"


def git(repo: Path, *args: str) -> None:
    subprocess.run([*GIT, "-C", str(repo), *args], check=True, capture_output=True)  # noqa: S603


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_a.py").write_text(TEST)
    (root / "src.py").write_text("x = 1\n")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "switch", "-q", "-c", "work")
    return root


def history() -> GitHistory:
    return GitHistory(find_git())


def kinds(repo: Path, base: str = "main") -> list[Kind]:
    diffs = history().diffs(str(repo), base)
    assert diffs is not None
    return [Kind(f.kind) for f in review(diffs.log or "", diffs.worktree).findings]


def test_uncommitted_weakening_is_found(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))

    assert kinds(repo) == [Kind.REMOVED]


def test_test_committed_on_the_branch_and_weakened_later_is_found(repo: Path) -> None:
    (repo / "tests" / "test_b.py").write_text("def test_b():\n    assert g() == 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "add b")
    (repo / "tests" / "test_b.py").write_text("def test_b():\n    assert g() == 2\n")
    git(repo, "commit", "-q", "-am", "weaken b")

    assert kinds(repo) == [Kind.REMOVED]


def test_added_skip_and_deleted_file_are_found(repo: Path) -> None:
    (repo / "tests" / "test_c.py").write_text("x = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "c")
    (repo / "tests" / "test_a.py").write_text("import pytest\n@pytest.mark.skip\n" + TEST)
    (repo / "tests" / "test_c.py").unlink()

    assert {Kind.SKIP, Kind.DELETED} <= set(kinds(repo))


def test_new_test_function_and_source_changes_are_no_finding(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(TEST + "\n\ndef test_b():\n    assert 2\n")
    (repo / "src.py").write_text("x = 2\n")
    git(repo, "commit", "-q", "-am", "add")

    assert kinds(repo) == []


def test_pushed_commits_leave_the_range(repo: Path, tmp_path: Path) -> None:
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", str(remote))
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))
    git(repo, "commit", "-q", "-am", "weaken")
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-q", "-u", "origin", "work")

    assert kinds(repo, base="main") == []


def test_no_base_or_upstream_checks_the_working_tree_only(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))
    git(repo, "commit", "-q", "-am", "weaken")

    diffs = history().diffs(str(repo), "origin/nope")

    assert diffs is not None
    assert diffs.log is None


def test_stop_blocks_once_and_remembers_it_in_the_git_folder(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))

    assert not guard_stop(str(repo), "main", history()).allow
    assert guard_stop(str(repo), "main", history()).allow
    assert (repo / ".git" / "work-flow" / "reported").is_file()


def reasons(repo: Path) -> Path:
    path = repo / REASONS_PATH
    path.parent.mkdir(exist_ok=True)
    return path


def test_diffs_read_the_reasons_in_the_working_tree_at_head_and_at_the_base(repo: Path) -> None:
    git(repo, "switch", "-q", "main")
    reasons(repo).write_text("at base\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base reasons")
    git(repo, "switch", "-q", "-c", "next")
    reasons(repo).write_text("at base\ncommitted\n")
    git(repo, "commit", "-q", "-am", "reason")
    reasons(repo).write_text("at base\ncommitted\nworking tree\n")

    diffs = history().diffs(str(repo / "tests"), "main")

    assert diffs is not None
    assert diffs.reasons.base == "at base\n"
    assert diffs.reasons.committed == "at base\ncommitted\n"
    assert diffs.reasons.worktree == "at base\ncommitted\nworking tree\n"
    assert diffs.reasons.warning is None


def test_missing_reasons_file_is_empty_without_a_warning(repo: Path) -> None:
    diffs = history().diffs(str(repo), "main")

    assert diffs is not None
    assert (diffs.reasons.worktree, diffs.reasons.committed, diffs.reasons.base) == ("", "", "")
    assert diffs.reasons.warning is None


def test_symlinked_reasons_file_is_ignored_with_a_warning(repo: Path, tmp_path: Path) -> None:
    target = tmp_path / "elsewhere"
    target.write_text("anything\n")
    reasons(repo).symlink_to(target)

    diffs = history().diffs(str(repo), "main")

    assert diffs is not None
    assert diffs.reasons.worktree == ""
    assert "symlink" in (diffs.reasons.warning or "")


def test_reasons_file_in_a_symlinked_folder_is_ignored_with_a_warning(repo: Path, tmp_path: Path) -> None:
    folder = tmp_path / "elsewhere"
    folder.mkdir()
    (folder / "test-reasons").write_text("anything\n")
    (repo / ".work-flow").symlink_to(folder)

    diffs = history().diffs(str(repo), "main")

    assert diffs is not None
    assert diffs.reasons.worktree == ""
    assert "symlink" in (diffs.reasons.warning or "")


def test_reasons_folder_entry_that_is_a_directory_is_ignored_with_a_warning(repo: Path) -> None:
    reasons(repo).mkdir()

    diffs = history().diffs(str(repo), "main")

    assert diffs is not None
    assert diffs.reasons.worktree == ""
    assert REASONS_PATH in (diffs.reasons.warning or "")


def test_push_does_not_show_a_reason_only_in_the_working_tree(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))
    git(repo, "commit", "-q", "-am", "weaken")
    finding = Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 1")
    reasons(repo).write_text(f"{finding.key} not committed yet\n")

    reason, _ = guard_push(str(repo), "main", history())

    assert reason is not None
    assert "not committed yet" not in reason


def test_reason_committed_at_the_base_does_not_clear_a_new_removal(repo: Path) -> None:
    finding = Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 1")
    git(repo, "switch", "-q", "main")
    reasons(repo).write_text(f"{finding.key} an old branch removed it\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "old reason")
    git(repo, "switch", "-q", "-c", "again")
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))

    assert not guard_stop(str(repo), "main", history()).allow


def test_no_repository_or_git_allows_with_a_warning(tmp_path: Path) -> None:
    assert guard_push(str(tmp_path), "main", history()) == (
        None,
        "test guard: no git repository or no commit; tests not checked",
    )
    assert GitHistory(None).diffs(str(tmp_path), "main") is None
    assert GitHistory(str(tmp_path / "no-git")).reported(str(tmp_path)) == frozenset()


def test_branch_reads_paths_pyproject_and_messages_since_the_merge_base(repo: Path) -> None:
    (repo / "pyproject.toml").write_text('[project]\ndependencies = ["httpx"]\n')
    (repo / "docs").mkdir()
    (repo / "docs" / "a b.md").write_text("x\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "Add httpx (ADR 0007)")

    branch = GitBranch(find_git()).branch(str(repo), "main")

    assert branch is not None
    assert branch.pyproject_before is None
    assert branch.pyproject_after == '[project]\ndependencies = ["httpx"]\n'
    assert sorted(branch.paths) == ["docs/a b.md", "pyproject.toml"]
    assert "ADR 0007" in branch.messages


def test_branch_without_the_base_is_none(repo: Path) -> None:
    assert GitBranch(find_git()).branch(str(repo), "origin/nope") is None


def test_works_from_a_subfolder_and_with_noprefix_diff_config(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))
    git(repo, "commit", "-q", "-am", "weaken")
    git(repo, "config", "diff.noprefix", "true")
    git(repo, "config", "diff.relative", "true")

    diffs = history().diffs(str(repo / "tests"), "main")

    assert diffs is not None
    found = review(diffs.log or "", diffs.worktree).findings
    assert [(f.path, f.kind) for f in found] == [("tests/test_a.py", Kind.REMOVED)]


def fake_git(folder: Path, body: str) -> str:
    """A git stand-in: a shell script that sees git's arguments as ``$@``."""
    script = folder / "fake-git"
    script.write_text(f"#!/bin/sh\n{body}\n")
    script.chmod(0o755)
    return str(script)


posix_only = pytest.mark.skipif(os.name == "nt", reason="the fake git is a shell script")


@posix_only
def test_git_killed_by_a_signal_counts_as_failed(repo: Path, tmp_path: Path) -> None:
    git_path = fake_git(tmp_path, "kill -9 $$")

    assert GitHistory(git_path).diffs(str(repo), "main") is None


@posix_only
def test_branch_is_none_when_reading_the_messages_fails(repo: Path, tmp_path: Path) -> None:
    git_path = fake_git(tmp_path, 'case "$*" in *" log "*) exit 1 ;; *merge-base*) echo abc ;; esac; exit 0')

    assert GitBranch(git_path).branch(str(repo), "main") is None


def test_unrunnable_git_reads_as_failed(repo: Path, tmp_path: Path) -> None:
    assert GitHistory(str(tmp_path / "no-git")).diffs(str(repo), "main") is None


def test_unreadable_store_reads_as_nothing_reported(repo: Path) -> None:
    (repo / ".git" / "work-flow" / "reported").mkdir(parents=True)

    assert history().reported(str(repo)) == frozenset()


def test_unwritable_store_is_ignored(repo: Path) -> None:
    (repo / ".git" / "work-flow").write_text("not a folder")

    history().record(str(repo), frozenset({"a"}))

    assert history().reported(str(repo)) == frozenset()


def test_records_add_up(repo: Path) -> None:
    history().record(str(repo), frozenset({"a"}))
    history().record(str(repo), frozenset({"b"}))

    assert history().reported(str(repo)) == frozenset({"a", "b"})


def test_test_named_files_without_tests_are_listed(repo: Path) -> None:
    (repo / "pkg").mkdir()
    (repo / "pkg" / "test_guard.py").write_text("def guard():\n    return 1\n")
    (repo / "pkg" / "test_b.py").write_text("class TestB:\n    def test_b(self):\n        pass\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "pkg")
    (repo / "pkg" / "test_guard.py").write_text("def guard():\n    return 2\n")

    diffs = history().diffs(str(repo / "pkg"), "main")

    assert diffs is not None
    assert diffs.without_tests == frozenset({"pkg/test_guard.py"})
    assert review(diffs.log or "", diffs.worktree, without_tests=diffs.without_tests).findings == ()


def test_without_tests_is_empty_when_every_test_named_file_holds_tests(repo: Path) -> None:
    diffs = history().diffs(str(repo), "main")

    assert diffs is not None
    assert diffs.without_tests == frozenset()


def test_git_grep_reads_test_definitions_like_the_guard(tmp_path: Path) -> None:
    for i, (line, _) in enumerate(TEST_DEFINITION_LINES):
        (tmp_path / f"{i}.py").write_text(f"{line}\n")

    listed = subprocess.run(  # noqa: S603
        ["git", "grep", "--no-index", "-l", "-E", TEST_DEFINITION, "--", "."],  # noqa: S607
        cwd=tmp_path, capture_output=True, encoding="utf-8", check=False,
    ).stdout.split()  # fmt: skip

    assert sorted(listed) == sorted(f"{i}.py" for i, (_, defines) in enumerate(TEST_DEFINITION_LINES) if defines)


def test_reasons_file_absent_at_the_base_reads_as_empty_without_a_warning(repo: Path) -> None:
    reasons(repo).write_text("on the branch\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "reason")

    diffs = history().diffs(str(repo / "tests"), "main")

    assert diffs is not None
    assert (diffs.reasons.committed, diffs.reasons.base) == ("on the branch\n", "")
    assert diffs.reasons.warning is None
    assert "reasons are ignored" not in (guard_stop(str(repo), "main", history()).message or "")


@posix_only
@pytest.mark.parametrize("kind", ["symlink", "folder"])
def test_a_committed_symlink_or_folder_at_the_reasons_path_reads_as_failed(repo: Path, kind: str) -> None:
    git(repo, "switch", "-q", "main")
    if kind == "symlink":
        reasons(repo).symlink_to("../src.py")
    else:
        (reasons(repo) / "entry").parent.mkdir()
        (reasons(repo) / "entry").write_text("anything\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", f"{kind} reasons")
    git(repo, "switch", "-q", "-c", "next")
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))

    diffs = history().diffs(str(repo), "main")
    verdict = guard_stop(str(repo), "main", history())

    assert diffs is not None
    assert (diffs.reasons.committed, diffs.reasons.base) == (None, None)
    assert "at the guard's base" in (verdict.message or "")


def test_a_submodule_at_the_reasons_path_reads_as_absent(repo: Path) -> None:
    done = subprocess.run(  # noqa: S603 - fixed command in a test
        [find_git() or "git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    )
    head = done.stdout.strip()
    git(repo, "switch", "-q", "main")
    git(repo, "update-index", "--add", "--cacheinfo", f"160000,{head},{REASONS_PATH}")
    git(repo, "commit", "-q", "-m", "gitlink at the reasons path")
    git(repo, "switch", "-q", "-c", "next")

    diffs = history().diffs(str(repo), "main")

    assert diffs is not None
    assert (diffs.reasons.committed, diffs.reasons.base) == ("", "")
    assert "reasons are ignored" not in (guard_stop(str(repo), "main", history()).message or "")


@posix_only
@pytest.mark.parametrize("failing", ['*" ls-tree "*" main "*', '*" show main:"*'])
def test_a_failed_read_of_the_reasons_file_at_the_base_is_none_and_warns(
    repo: Path, tmp_path: Path, failing: str
) -> None:
    git(repo, "switch", "-q", "main")
    reasons(repo).write_text("at base\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base reasons")
    git(repo, "switch", "-q", "-c", "next")
    (repo / "tests" / "test_a.py").write_text(TEST.replace("1", "2"))
    real = find_git()
    # Real git, except that one step reading the file at main fails as on a broken object.
    git_path = fake_git(tmp_path, f'case "$*" in {failing}) exit 128 ;; esac\nexec "{real}" "$@"')

    diffs = GitHistory(git_path).diffs(str(repo), "main")
    verdict = guard_stop(str(repo), "main", GitHistory(git_path))

    assert diffs is not None
    assert diffs.log is not None  # the log step still worked
    assert diffs.reasons.base is None
    assert diffs.reasons.committed == "at base\n"
    assert "reasons are ignored" in (verdict.message or "")


@posix_only
@pytest.mark.parametrize(("status", "listed"), [(0, {"a/test_b.py"}), (1, {"a/test_b.py"}), (2, set())])
def test_grep_listing_is_read_on_exit_0_or_1_only(repo: Path, tmp_path: Path, status: int, listed: set[str]) -> None:
    git_path = fake_git(tmp_path, f'case "$*" in *" grep "*) printf "a/test_b.py\\0"; exit {status} ;; esac; exit 0')

    diffs = GitHistory(git_path).diffs(str(repo), "main")

    assert diffs is not None
    assert diffs.without_tests == frozenset(listed)


FAKE = '''class FakeClock:
    """A clock that never moves."""

    def __init__(self, now, step=1):
        # keep the time fixed
        self.now = now


def test_a():
    assert render() == (
        """Total: 5
        rows: 3"""
    )
'''


def test_docstring_comment_and_kept_signature_changes_are_no_finding(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(FAKE)
    git(repo, "commit", "-q", "-am", "fake")
    changed = (
        FAKE.replace("A clock", "A fake clock")
        .replace("step=1)", "step=1, zone=None)")
        .replace("keep the time", "the time stays")
    )
    (repo / "tests" / "test_a.py").write_text(changed)

    assert kinds(repo, base="HEAD") == []


def test_changed_expected_string_in_an_assertion_is_found(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text(FAKE)
    git(repo, "commit", "-q", "-am", "fake")
    (repo / "tests" / "test_a.py").write_text(FAKE.replace("Total: 5", "Total: 6"))

    assert kinds(repo, base="HEAD") == [Kind.REMOVED]


def test_skips_on_new_existing_and_moved_tests_read_with_context_lines(repo: Path) -> None:
    path = repo / "tests" / "test_a.py"
    path.write_text("import pytest\n\n\n" + TEST)
    git(repo, "commit", "-q", "-am", "import")
    new = "\n\n@pytest.mark.skip\ndef test_b():\n    assert g()\n"

    path.write_text("import pytest\n\n\n" + TEST + new)
    added_new = kinds(repo)
    path.write_text("import pytest\n\n\n@pytest.mark.skip\n" + TEST)
    skipped_existing = kinds(repo)
    path.write_text("import pytest\n\n\n" + new.replace("test_b", "test_a"))
    moved = kinds(repo)

    assert added_new == []
    assert skipped_existing == [Kind.SKIP]
    assert moved == [Kind.SKIP, Kind.REMOVED]  # the skip, and the body's changed assertion
