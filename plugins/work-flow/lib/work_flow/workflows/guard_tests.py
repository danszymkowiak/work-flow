"""Use cases: run the test guard on the unpushed changes, at stop and at push."""

from dataclasses import dataclass, replace
from typing import Protocol

from work_flow.domain.test_guard import Review, Verdict, on_push, on_stop, review


@dataclass(frozen=True)
class Diffs:
    """The unpushed commits' patches (``None`` without upstream or base) and the working tree's.

    ``without_tests``: the files named like tests that hold no test in the working tree.
    """

    log: str | None
    worktree: str
    without_tests: frozenset[str] = frozenset()


class History(Protocol):
    """Reads the repository's changes and remembers which findings were reported."""

    def diffs(self, project_dir: str, base: str) -> Diffs | None:
        """Return the changes to test and config files, or ``None`` without git or a commit."""
        ...

    def reported(self, project_dir: str) -> frozenset[str]:
        """Return the keys of findings already reported."""
        ...

    def record(self, project_dir: str, keys: frozenset[str]) -> None:
        """Remember these findings as reported."""
        ...


def _review(project_dir: str, base: str, history: History) -> tuple[Review | None, str | None]:
    diffs = history.diffs(project_dir, base)
    if diffs is None:
        return None, "test guard: no git repository or no commit; tests not checked"
    warning = None
    if diffs.log is None:
        warning = f"test guard: no upstream and no {base}; uncommitted changes only were checked"
    return review(diffs.log or "", diffs.worktree, diffs.without_tests), warning


def guard_stop(project_dir: str, base: str, history: History) -> Verdict:
    """Block the first stop after a new finding; afterwards only show the findings."""
    found, warning = _review(project_dir, base, history)
    if found is None:
        return Verdict(allow=True, message=warning)
    verdict, record = on_stop(found, reported=history.reported(project_dir))
    if record:
        history.record(project_dir, record)
    if warning:
        verdict = replace(verdict, message=f"{warning}\n{verdict.message or ''}".strip())
    return verdict


def guard_push(project_dir: str, base: str, history: History) -> tuple[str | None, str | None]:
    """Return why the user should approve this push (``None``: nothing found), and a warning."""
    found, warning = _review(project_dir, base, history)
    return (None if found is None else on_push(found)), warning
