from dataclasses import dataclass, field

from work_flow.workflows.guard_tests import Diffs, guard_push, guard_stop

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
