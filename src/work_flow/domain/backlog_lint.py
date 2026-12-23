"""Backlog lint: a task that is In Progress must have acceptance criteria."""

import re
from collections.abc import Mapping

TASKS_DIR = "backlog/tasks"
_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_FIELD = re.compile(r"^(id|status):\s*['\"]?(.*?)['\"]?\s*$", re.MULTILINE)
_CRITERIA = re.compile(r"<!-- AC:BEGIN -->(.*?)<!-- AC:END -->", re.DOTALL)
_CHECKBOX = re.compile(r"^- \[[ xX]\] ", re.MULTILINE)


def _problem(path: str, text: str) -> str | None:
    text = text.replace("\r\n", "\n")
    frontmatter = _FRONTMATTER.match(text)
    fields = dict(_FIELD.findall(frontmatter.group(1))) if frontmatter else {}
    if fields.get("status") != "In Progress":
        return None
    criteria = _CRITERIA.search(text)
    if criteria and _CHECKBOX.search(criteria.group(1)):
        return None
    return f"{path}: {fields.get('id') or path} is In Progress without acceptance criteria"


def lint(tasks: Mapping[str, str]) -> tuple[str, ...]:
    """Return one problem per In Progress task without acceptance criteria, by path."""
    return tuple(p for path in sorted(tasks) if (p := _problem(path, tasks[path])) is not None)
