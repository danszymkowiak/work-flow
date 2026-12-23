"""Use cases: run the type guard on a branch's changes, at stop, at push and in CI."""

from dataclasses import dataclass
from typing import Protocol

from work_flow.domain.test_guard import Verdict, parse_reasons
from work_flow.domain.type_guard import (
    REASONS_PATH,
    Snapshot,
    describe,
    find,
    on_push,
    on_stop,
    unexplained,
)
from work_flow.workflows.guard_tests import Reasons


@dataclass(frozen=True)
class Changes:
    """What a branch changed; ``based`` is false when the base branch could not be found."""

    snapshot: Snapshot
    reasons: Reasons
    based: bool


class ChangeReader(Protocol):
    """Reads the Python and tool configuration files that changed."""

    def changes(self, project_dir: str, base: str, *, worktree: bool) -> Changes | None:
        """Return the changes since the branch left ``base``, or ``None`` if they cannot be read."""
        ...


class Reported(Protocol):
    """Remembers which findings were reported."""

    def reported(self, project_dir: str) -> frozenset[str]:
        """Return the keys of findings already reported."""
        ...

    def record(self, project_dir: str, keys: frozenset[str]) -> None:
        """Remember these findings as reported."""
        ...


def _reasons(reasons: Reasons, *, committed: bool) -> dict[str, str]:
    """Return the reasons new since the base; none when a version cannot be read (ADR 0023)."""
    text = reasons.committed if committed else reasons.worktree
    if text is None or reasons.base is None:
        return {}
    return parse_reasons(text, base=reasons.base)


def guard_types_stop(project_dir: str, changes: Changes, history: Reported) -> Verdict:
    """Block the first stop after a type check was switched off without a reason."""
    verdict, record = on_stop(
        find(changes.snapshot),
        reported=history.reported(project_dir),
        reasons=_reasons(changes.reasons, committed=False),
    )
    if record:
        history.record(project_dir, record)
    return verdict


def guard_types_push(project_dir: str, base: str, reader: ChangeReader) -> tuple[str | None, str | None]:
    """Return why the user should approve this push (``None``: nothing found), and a warning."""
    changes = reader.changes(project_dir, base, worktree=False)
    if changes is None:
        return None, None
    warning = None if changes.based else f"type guard: no {base}; compared with the upstream branch, if any"
    return on_push(find(changes.snapshot), reasons=_reasons(changes.reasons, committed=True)), warning


def check_types_guard(root: str, base: str, reader: ChangeReader) -> str | None:
    """Return what the branch switched off without a committed reason; ``""`` when clean.

    ``None`` when the branch cannot be compared: CI must not pass because the base is missing.
    """
    changes = reader.changes(root, base, worktree=False)
    if changes is None or not changes.based:
        return None
    left = unexplained(find(changes.snapshot), _reasons(changes.reasons, committed=True))
    text = describe(left) if left else ""
    if left and changes.reasons.base is None:
        text += f"\n{REASONS_PATH} could not be read at the base; its reasons are ignored"
    return text
