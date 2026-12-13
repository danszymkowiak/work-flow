"""Use case: check that a branch's dependency and contract changes cite a decision."""

from typing import Protocol

from work_flow.domain.decision_check import Branch, check


class BranchReader(Protocol):
    """Reads what a branch changed since it left its base."""

    def branch(self, root: str, base: str) -> Branch | None:
        """Return the branch's changes, or ``None`` if they cannot be read."""
        ...


def check_decisions(root: str, base: str, reader: BranchReader) -> tuple[str, ...] | None:
    """Return the problems (empty when clean), or ``None`` if the branch cannot be read."""
    branch = reader.branch(root, base)
    return None if branch is None else check(branch)
