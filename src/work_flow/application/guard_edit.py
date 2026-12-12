"""Use case: decide on an edit tool call for the test guard hook."""

import posixpath
from collections.abc import Mapping
from typing import Protocol

from work_flow.domain.test_guard import (
    OVERRIDE_PATH,
    Verdict,
    decide,
    edited_text,
    is_pure_addition,
    is_test_path,
    repo_relative,
)


class Repository(Protocol):
    """What the guard needs to know about the repository and its files."""

    def real_path(self, path: str) -> str:
        """Return ``path`` with symlinks resolved."""
        ...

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
    relative = (
        None
        if root is None
        else repo_relative(repository.real_path(file_path), repository.real_path(root))
    )
    path = relative or file_path.replace("\\", "/")
    if not is_test_path(path):
        return Verdict(allow=True)
    on_base = None
    if root is not None and relative is not None:
        on_base = repository.exists_on_base(root, base, path)
    override = root is not None and repository.exists(posixpath.join(root, OVERRIDE_PATH))
    current = repository.read_current(file_path)
    after = edited_text(tool, tool_input, current)
    additions_only = after is not None and is_pure_addition(current or "", after)
    return decide(path, on_base=on_base, override=override, additions_only=additions_only)
