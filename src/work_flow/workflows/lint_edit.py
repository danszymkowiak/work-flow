"""Use case: run ruff on a Python file right after Claude edited it."""

import posixpath
from collections.abc import Iterator

from work_flow.domain.python_tools import RUFF_ARGS, ruff_feedback
from work_flow.domain.tool_config import read_ruff
from work_flow.domain.type_guard import is_python
from work_flow.workflows.check_on_stop import PythonTools

RUFF_TIMEOUT = 20


def _folders(path: str) -> Iterator[str]:
    """Yield the folders holding ``path``, the nearest first and the project's root (``""``) last."""
    folder = posixpath.dirname(path)
    while folder:
        yield folder
        folder = posixpath.dirname(folder)
    yield ""


def lint_edit(project_dir: str, path: str, tools: PythonTools) -> tuple[str | None, str | None]:
    """Lint ``path`` (relative to the project); return the message for Claude and the user's notice.

    Nothing is said about other files, or in a project that has not configured ruff.
    """
    if not is_python(path):
        return None, None
    if not any(read_ruff(tools.configs(posixpath.join(project_dir, folder))) for folder in _folders(path)):
        return None, None
    run = tools.ruff(project_dir, (*RUFF_ARGS, "--", path), RUFF_TIMEOUT)
    return (None, None) if run is None else ruff_feedback(run)
