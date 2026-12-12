"""Test guard: keep agents from weakening tests that already exist on the base branch.

New test files, and additions to existing ones, are always fine. Changing or removing lines of
a test file that exists on the base branch is blocked unless the override file exists. This is
a guardrail, not a security boundary: when the base branch cannot be checked, edits go through
with a warning.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath

OVERRIDE_PATH = ".work-flow/allow-test-edits"
_TEST_NAME = re.compile(r"(^test_.*|.*_test)\.py$")

type Change = tuple[str, str]


@dataclass(frozen=True)
class Verdict:
    """Whether the edit may go ahead, and what to tell the agent."""

    allow: bool
    message: str | None = None


def is_test_path(path: str) -> bool:
    """Tell whether a path is a test file: in a ``tests`` folder, ``test_*.py``, ``*_test.py``."""
    parts = PurePosixPath(path).parts
    return "tests" in parts[:-1] or bool(_TEST_NAME.match(parts[-1] if parts else ""))


def is_pure_addition(old: str, new: str) -> bool:
    """Tell whether every line of ``old`` is still in ``new``, in order."""
    remaining = iter(new.splitlines())
    return all(line in remaining for line in old.splitlines())


def changes_for(
    tool: str, tool_input: Mapping[str, object], current: str | None
) -> list[Change] | None:
    """Return the (old, new) text pairs an edit tool call makes, or ``None`` if unknown."""
    if tool == "Edit":
        return _pairs([tool_input])
    if tool == "MultiEdit":
        edits = tool_input.get("edits")
        return _pairs(edits) if isinstance(edits, list) else None
    if tool == "Write":
        content = tool_input.get("content")
        return [(current or "", content)] if isinstance(content, str) else None
    return None


def _pairs(edits: Sequence[object]) -> list[Change] | None:
    pairs: list[Change] = []
    for edit in edits:
        if not isinstance(edit, Mapping):
            return None
        old, new = edit.get("old_string"), edit.get("new_string")
        if not isinstance(old, str) or not isinstance(new, str):
            return None
        pairs.append((old, new))
    return pairs


def decide(path: str, *, on_base: bool | None, override: bool, additions_only: bool) -> Verdict:
    """Decide on an edit to ``path`` (relative to the repository root)."""
    if not is_test_path(path) or override:
        return Verdict(allow=True)
    if on_base is None:
        return Verdict(
            allow=True,
            message=f"test guard: cannot check {path} against the base branch; edit allowed",
        )
    if not on_base or additions_only:
        return Verdict(allow=True)
    return Verdict(
        allow=False,
        message=(
            f"test guard: {path} exists on the base branch, and this edit changes or removes "
            "existing lines. Add new tests instead of changing existing ones. If the change is "
            f"really needed, ask the user to create {OVERRIDE_PATH} in the repository root."
        ),
    )
