"""Decision check: a change to dependencies or import contracts must cite a decision.

A reference is a changed ``docs/decisions/*.md`` on the branch, or ``ADR NNNN`` or a
``docs/decisions/`` path in one of its commit messages.
"""

import re
import tomllib
from dataclasses import dataclass
from pathlib import PurePosixPath

PYPROJECT = "pyproject.toml"
_REFERENCE = re.compile(r"\bADR[ -]?\d{4}\b|docs/decisions/\d{4}", re.IGNORECASE)
_WATCHED = (
    ("project", "dependencies"),
    ("project", "optional-dependencies"),
    ("dependency-groups",),
    ("tool", "importlinter"),
)


@dataclass(frozen=True)
class Branch:
    """What a branch changed: ``pyproject.toml`` before and after, paths, commit messages."""

    pyproject_before: str | None
    pyproject_after: str | None
    paths: tuple[str, ...]
    messages: str


def _watched(text: str | None) -> list[object]:
    if text is None:
        return []
    try:
        document: object = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return ["unreadable"]
    values: list[object] = []
    for keys in _WATCHED:
        value = document
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        values.append(value)
    return values


def _is_watched_file(path: str) -> bool:
    name = PurePosixPath(path).name
    in_requirements = PurePosixPath(path).parent.name == "requirements"
    is_requirements = name.startswith("requirements") or in_requirements
    return name == ".importlinter" or (is_requirements and name.endswith(".txt"))


def _is_decision(path: str) -> bool:
    return path.startswith("docs/decisions/") and path.endswith(".md")


def check(branch: Branch) -> tuple[str, ...]:
    """Return a problem if the branch changes dependencies or contracts without a reference."""
    changed = [p for p in branch.paths if _is_watched_file(p)]
    if _watched(branch.pyproject_before) != _watched(branch.pyproject_after):
        changed.insert(0, f"{PYPROJECT} (dependencies or import contracts)")
    referenced = any(map(_is_decision, branch.paths)) or _REFERENCE.search(branch.messages)
    if not changed or referenced:
        return ()
    return (
        f"decision check: {', '.join(changed)} changed without a decision reference. Add or "
        "update an ADR in docs/decisions/, or cite one (ADR NNNN) in a commit message.",
    )
