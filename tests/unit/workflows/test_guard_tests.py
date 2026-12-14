from dataclasses import dataclass, field

from work_flow.domain.test_guard import Finding, Kind
from work_flow.workflows.guard_tests import Diffs, Reasons, guard_push, guard_stop

WEAKENED = (
    "diff --git a/tests/test_a.py b/tests/test_a.py\n--- a/tests/test_a.py\n"
    "+++ b/tests/test_a.py\n@@ -1 +1 @@\n-    assert f() == 1\n+    assert f() == 2\n"
)


@dataclass
class FakeHistory:
    found: Diffs | None = None
    keys: set[str] = field(default_factory=set)
    asked: list[tuple[str, str]] = field(default_factory=list)

    def diffs(self, project_dir: str, base: str) -> Diffs | None:
        self.asked.append((project_dir, base))
        return self.found

    def reported(self, project_dir: str) -> frozenset[str]:
        return frozenset(self.keys)

    def record(self, project_dir: str, keys: frozenset[str]) -> None:
        self.keys |= keys


def test_stop_blocks_once_then_shows_the_finding() -> None:
    history = FakeHistory(Diffs(log="", worktree=WEAKENED))

    first = guard_stop("/p", "main", history)
    second = guard_stop("/p", "main", history)

    assert not first.allow
    assert second.allow
    assert "assert f() == 1" in (second.notice or "")
    assert history.asked == [("/p", "main"), ("/p", "main")]


def test_stop_without_git_allows_with_a_warning() -> None:
    verdict = guard_stop("/p", "main", FakeHistory())

    assert verdict.allow
    assert "not checked" in (verdict.message or "")


def test_stop_without_upstream_or_base_checks_the_working_tree_with_a_warning() -> None:
    history = FakeHistory(Diffs(log=None, worktree=WEAKENED))

    verdict = guard_stop("/p", "origin/main", history)

    assert not verdict.allow
    assert "uncommitted changes only" in (verdict.message or "")


def test_stop_warning_stays_on_an_allowed_stop() -> None:
    verdict = guard_stop("/p", "main", FakeHistory(Diffs(log=None, worktree="")))

    assert verdict.allow
    assert "uncommitted changes only" in (verdict.message or "")


def test_push_asks_with_the_findings() -> None:
    reason, warning = guard_push("/p", "main", FakeHistory(Diffs(log=WEAKENED, worktree="")))

    assert "assert f() == 1" in (reason or "")
    assert warning is None


def test_push_without_git_does_not_ask_and_warns() -> None:
    reason, warning = guard_push("/p", "main", FakeHistory())

    assert reason is None
    assert "not checked" in (warning or "")


def test_stop_shows_the_same_findings_only_once() -> None:
    history = FakeHistory(Diffs(log="", worktree=WEAKENED))

    guard_stop("/p", "main", history)
    guard_stop("/p", "main", history)
    third = guard_stop("/p", "main", history)

    assert third.allow
    assert third.notice is None


def test_test_named_files_without_tests_are_not_judged() -> None:
    changed = WEAKENED.replace("tests/test_a.py", "src/test_guard.py")
    history = FakeHistory(Diffs("", changed, without_tests=frozenset({"src/test_guard.py"})))

    assert guard_stop("/p", "main", history).allow


def weakened_key() -> str:
    return Finding("tests/test_a.py", Kind.REMOVED, "assert f() == 1").key


def test_stop_with_a_reason_for_the_finding_does_not_block() -> None:
    reasons = Reasons(worktree=f"{weakened_key()} the task changed f\n")
    history = FakeHistory(Diffs(log="", worktree=WEAKENED, reasons=reasons))

    verdict = guard_stop("/p", "main", history)

    assert verdict.allow
    assert "the task changed f" in (verdict.notice or "")


def test_push_shows_the_reasons_and_still_asks() -> None:
    reasons = Reasons(committed=f"{weakened_key()} the task changed f\n")
    history = FakeHistory(Diffs(log=WEAKENED, worktree="", reasons=reasons))

    reason, _ = guard_push("/p", "main", history)

    assert "the task changed f" in (reason or "")


def test_push_shows_only_committed_reasons_new_since_the_base() -> None:
    entry = f"{weakened_key()} the task changed f\n"
    uncommitted = Reasons(worktree=entry)
    at_base = Reasons(committed=entry, base=entry)

    for reasons in (uncommitted, at_base):
        history = FakeHistory(Diffs(log=WEAKENED, worktree="", reasons=reasons))
        reason, _ = guard_push("/p", "main", history)
        assert reason is not None
        assert "the task changed f" not in reason


def test_stop_ignores_a_reason_already_at_the_base() -> None:
    entry = f"{weakened_key()} the task changed f\n"
    reasons = Reasons(worktree=entry, committed=entry, base=entry)

    verdict = guard_stop("/p", "main", FakeHistory(Diffs("", WEAKENED, reasons=reasons)))

    assert not verdict.allow


def test_an_unreadable_reasons_file_is_a_warning_at_stop_only() -> None:
    reasons = Reasons(warning="test guard: .work-flow/test-reasons is a symlink; reasons ignored")
    history = FakeHistory(Diffs(log="", worktree="", reasons=reasons))

    verdict = guard_stop("/p", "main", history)
    _, warning = guard_push("/p", "main", history)

    assert verdict.allow
    assert "is a symlink" in (verdict.message or "")
    assert warning is None  # push reads the committed file


def test_the_no_upstream_warning_comes_before_the_reasons_file_warning() -> None:
    reasons = Reasons(warning="test guard: .work-flow/test-reasons is a symlink; reasons ignored")

    verdict = guard_stop("/p", "origin/main", FakeHistory(Diffs(log=None, worktree="", reasons=reasons)))

    message = verdict.message or ""
    assert 0 <= message.index("uncommitted changes only") < message.index("is a symlink")


def test_a_failed_read_at_the_base_clears_nothing_at_stop_or_push_with_a_warning() -> None:
    entry = f"{weakened_key()} the task changed f\n"
    reasons = Reasons(worktree=entry, committed=entry, base=None)

    verdict = guard_stop("/p", "main", FakeHistory(Diffs("", WEAKENED, reasons=reasons)))
    reason, warning = guard_push("/p", "main", FakeHistory(Diffs(WEAKENED, "", reasons=reasons)))

    assert not verdict.allow
    assert "reasons are ignored" in (verdict.message or "")
    assert reason is not None
    assert "the task changed f" not in reason
    assert "reasons are ignored" in (warning or "")


def test_a_failed_read_at_head_clears_nothing_at_push_with_a_warning() -> None:
    entry = f"{weakened_key()} the task changed f\n"
    reasons = Reasons(worktree=entry, committed=None)

    reason, warning = guard_push("/p", "main", FakeHistory(Diffs(WEAKENED, "", reasons=reasons)))
    verdict = guard_stop("/p", "main", FakeHistory(Diffs("", WEAKENED, reasons=reasons)))

    assert reason is not None
    assert "the task changed f" not in reason
    assert "HEAD" in (warning or "")
    assert verdict.allow  # stop reads the working tree, not HEAD
    assert "HEAD" not in (verdict.message or "")
