"""Git queries through the ``git`` command."""

import os
import subprocess
from pathlib import Path


def _git(cwd: str, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(  # noqa: S603 - fixed git arguments, no shell
            ["git", "-C", cwd, *args],  # noqa: S607 - git is found on PATH by design
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return None


class GitRepository:
    """Answers the test guard's questions with git and the local disk."""

    def real_path(self, path: str) -> str:
        """Return ``path`` with symlinks resolved."""
        return os.path.realpath(path)

    def root_of(self, path: str) -> str | None:
        """Return the root of the git repository holding ``path``, or ``None``."""
        start = Path(path).parent
        while not start.is_dir() and start != start.parent:
            start = start.parent
        result = _git(str(start), "rev-parse", "--show-toplevel")
        if result is None or result.returncode != 0:
            return None
        return result.stdout.strip()

    def exists_on_base(self, root: str, base: str, path: str) -> bool | None:
        """Whether ``path`` exists on ``base``; ``None`` if the base cannot be found."""
        verify = _git(root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")
        if verify is None or verify.returncode != 0:
            return None
        found = _git(root, "cat-file", "-e", f"{base}:{path}")
        return found is not None and found.returncode == 0

    def read_current(self, path: str) -> str | None:
        """Return the file's current text, or ``None`` if it does not exist."""
        try:
            return Path(path).read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            return None

    def exists(self, path: str) -> bool:
        """Whether the file exists now."""
        return Path(path).exists()
