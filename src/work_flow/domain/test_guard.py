"""Test guard: keep agents from weakening tests that already exist on the base branch.

New test files, and additions to existing ones, are always fine. Changing or removing lines of
a test file that exists on the base branch is blocked unless the override file exists. This is
a guardrail, not a security boundary: when the base branch cannot be checked, edits go through
with a warning.
"""

import posixpath
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

OVERRIDE_PATH = ".work-flow/allow-test-edits"
_TEST_NAME = re.compile(r"(^test_.*|.*_test)\.py$")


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


def repo_relative(path: str, root: str) -> str | None:
    """Return ``path`` relative to ``root`` with forward slashes, or ``None`` if outside it.

    Claude passes Windows paths with backslashes and git returns them with forward slashes,
    so both are normalised before comparing. The root is matched without regard to case
    (Windows and macOS file systems ignore it); the rest of the path keeps its case.
    """
    path, root = _slashes(path), _slashes(root).rstrip("/")
    prefix, separator = path[: len(root)], path[len(root) : len(root) + 1]
    if prefix.casefold() != root.casefold() or separator != "/":
        return None
    relative = path[len(root) + 1 :].strip("/")
    return relative or None


def _slashes(path: str) -> str:
    return posixpath.normpath(path.replace("\\", "/").removeprefix("//?/"))


def edited_text(tool: str, tool_input: Mapping[str, object], current: str | None) -> str | None:
    """Return the whole file's text after the edit tool call, or ``None`` if unknown."""
    if tool == "Write":
        content = tool_input.get("content")
        return content if isinstance(content, str) else None
    if tool == "Edit":
        edits: object = [tool_input]
    elif tool == "MultiEdit":
        edits = tool_input.get("edits")
    else:
        return None
    if not isinstance(edits, list) or current is None:
        return None
    text = current
    for edit in edits:
        applied = _apply(edit, text)
        if applied is None:
            return None
        text = applied
    return text


def _apply(edit: object, text: str) -> str | None:
    """Apply one edit, or ``None`` if ``old_string`` is not in the text exactly.

    The Edit tool also matches curly quotes to straight ones and then rewrites quotes in
    ``new_string``; that rule is not documented, so such an edit is unknown and treated
    as a change.
    """
    if not isinstance(edit, Mapping):
        return None
    old, new = edit.get("old_string"), edit.get("new_string")
    if not isinstance(old, str) or not isinstance(new, str) or not old or old not in text:
        return None
    return text.replace(old, new) if edit.get("replace_all") is True else text.replace(old, new, 1)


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
