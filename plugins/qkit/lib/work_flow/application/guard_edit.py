"""Use case: decide on an edit tool call for the test guard hook."""

import posixpath
from collections.abc import Mapping
from typing import Protocol

from work_flow.domain.test_guard import (
    OVERRIDE_PATH,
    Verdict,
    changes_for,
    decide,
    is_pure_addition,
    is_test_path,
)


class Repository(Protocol):
    """What the guard needs to know about the repository and its files."""

    def root_of(self, path: str) -> str | None:
        """Return the root of the git repository holding ``path``, or ``None``."""
        ...

    def exists_on_base(self, root: str, base: str, path: str) -> bool | None:
        """Whether ``path`` exists on ``base``; ``None`` if that cannot be checked."""
        ...

    def read_current(self, path: str) -> str | None:
        """Return the file's current text, or ``None`` if it does not exist."""
        ...

    def exists(self, path: str) -> bool:
        """Whether the file exists now."""
        ...


def guard_edit(
    tool: str, tool_input: Mapping[str, object], base: str, repository: Repository
) -> Verdict:
    """Allow or block one Edit, MultiEdit or Write call."""
    file_path = tool_input.get("file_path")
    if not isinstance(file_path, str):
        return Verdict(allow=True, message="test guard: no file_path in the tool input; allowed")
    root = repository.root_of(file_path)
    path = file_path if root is None else posixpath.relpath(file_path, root)
    if not is_test_path(path):
        return Verdict(allow=True)
    on_base = None if root is None else repository.exists_on_base(root, base, path)
    override = root is not None and repository.exists(posixpath.join(root, OVERRIDE_PATH))
    changes = changes_for(tool, tool_input, repository.read_current(file_path))
    additions_only = changes is not None and all(is_pure_addition(old, new) for old, new in changes)
    return decide(path, on_base=on_base, override=override, additions_only=additions_only)
