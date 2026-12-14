"""Use cases: run the test guard on the unpushed changes, at stop and at push."""

from dataclasses import dataclass, replace
from typing import Protocol

from work_flow.domain.test_guard import (
    REASONS_PATH,
    Review,
    Verdict,
    on_push,
    on_stop,
    parse_reasons,
    review,
)


@dataclass(frozen=True)
class Reasons:
    """The reasons file (``REASONS_PATH``) in the working tree, at HEAD and at the guard's base.

    Each is ``""`` when the file is missing there; ``committed`` and ``base`` are ``None`` when
    they cannot be read (git failed, or a symlink or folder is there), and then no reason
    counts. ``warning``: why the working tree's file was not read (a symlink, a folder,
    unreadable); it then reads as ``""``.
    """

    worktree: str = ""
    committed: str | None = ""
    base: str | None = ""
    warning: str | None = None


@dataclass(frozen=True)
class Diffs:
    """The unpushed commits' patches (``None`` without upstream or base) and the working tree's.

    ``without_tests``: the files named like tests that hold no test in the working tree.
    ``reasons``: the reasons file's versions.
    """

    log: str | None
    worktree: str
    without_tests: frozenset[str] = frozenset()
    reasons: Reasons = Reasons()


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


def _review(
    project_dir: str, base: str, history: History, *, push: bool
) -> tuple[Review | None, dict[str, str], str | None]:
    """Review the changes; return the reasons new since the base, and any warnings.

    At push the committed reasons count, at stop the working tree's (committed with the change).
    """
    diffs = history.diffs(project_dir, base)
    if diffs is None:
        return None, {}, "test guard: no git repository or no commit; tests not checked"
    # Push reads the committed file, so the working tree's warning is for the stop only.
    warnings = [None if push else diffs.reasons.warning]
    if diffs.log is None:  # first: it says how much was checked at all
        warnings.insert(0, f"test guard: no upstream and no {base}; uncommitted changes only were checked")
    files = diffs.reasons
    text = files.committed if push else files.worktree
    reasons: dict[str, str] = {}
    if files.base is None:  # old entries could count as new: none counts
        warnings.append(
            f"test guard: cannot read {REASONS_PATH} at the guard's base (HEAD without upstream or base);"
            " its reasons are ignored"
        )
    elif text is None:
        warnings.append(f"test guard: cannot read {REASONS_PATH} at HEAD; its reasons are ignored")
    else:
        reasons = parse_reasons(text, base=files.base)
    found = review(diffs.log or "", diffs.worktree, diffs.without_tests)
    return found, reasons, "\n".join(w for w in warnings if w) or None


def guard_stop(project_dir: str, base: str, history: History) -> Verdict:
    """Block the first stop after a new finding without a reason; otherwise show the findings."""
    found, reasons, warning = _review(project_dir, base, history, push=False)
    if found is None:
        return Verdict(allow=True, message=warning)
    reported = history.reported(project_dir)
    verdict, record = on_stop(found, reported=reported, reasons=reasons)
    if record:
        history.record(project_dir, record)
    if warning:
        verdict = replace(verdict, message=f"{warning}\n{verdict.message or ''}".strip())
    return verdict


def guard_push(project_dir: str, base: str, history: History) -> tuple[str | None, str | None]:
    """Return why the user should approve this push (``None``: nothing found), and a warning."""
    found, reasons, warning = _review(project_dir, base, history, push=True)
    return (None if found is None else on_push(found, reasons=reasons)), warning
