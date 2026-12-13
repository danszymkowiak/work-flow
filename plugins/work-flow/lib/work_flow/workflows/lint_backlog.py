"""Use case: lint the backlog's task files."""

from typing import Protocol

from work_flow.domain.backlog_lint import TASKS_DIR, lint


class TreeReader(Protocol):
    """Reads the files below a folder."""

    def read_tree(self, root: str, under: str) -> dict[str, bytes]:
        """Return the files below ``root/under``, keyed by their path relative to ``root``."""
        ...


def lint_backlog(root: str, reader: TreeReader) -> tuple[str, ...]:
    """Return the problems in ``root``'s backlog tasks."""
    files = reader.read_tree(root, TASKS_DIR)
    tasks = {
        path: content.decode("utf-8", errors="replace")
        for path, content in files.items()
        if path.endswith(".md")
    }
    return lint(tasks)
