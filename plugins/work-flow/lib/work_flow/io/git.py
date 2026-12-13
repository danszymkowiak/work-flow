"""Git queries for the test guard, through the ``git`` command."""

import subprocess
from pathlib import Path

from work_flow.domain.decision_check import PYPROJECT, Branch
from work_flow.domain.test_guard import PATHSPECS, REASONS_PATH, TEST_DEFINITION, TEST_NAMED
from work_flow.workflows.guard_tests import Diffs, Reasons

# Fixed prefixes and root-relative paths, whatever the user's diff config says.
_DIFF = (
    "-w", "-U1", "--inter-hunk-context=0", "-M", "--no-color", "--no-ext-diff", "--no-textconv",
    "--src-prefix=a/", "--dst-prefix=b/", "--no-relative",
)  # fmt: skip
_REPORTED = Path("work-flow") / "reported"
_REGULAR_FILE = ("100644", "100755")  # ls-tree modes; a symlink is 120000, a folder 040000
_GITLINK = "160000"


class _Git:
    def __init__(self, git: str | None) -> None:
        """Run ``git`` (a full path, or ``None`` when git was not found)."""
        self._git = git

    def _run(self, cwd: str, *args: str, ok: tuple[int, ...] = (0,)) -> str | None:
        """Return git's output, or ``None`` when it fails or exits with a status not in ``ok``."""
        if self._git is None:
            return None
        try:
            result = subprocess.run(  # noqa: S603 - fixed git arguments, no shell
                [self._git, "-C", cwd, "-c", "core.quotePath=false", *args],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except OSError:
            return None
        return result.stdout if result.returncode in ok else None


class GitBranch(_Git):
    """Reads what a branch changed since it left its base."""

    def branch(self, root: str, base: str) -> Branch | None:
        """Return the branch's changes since its merge base with ``base``, or ``None``."""
        fork = self._run(root, "merge-base", base, "HEAD")
        if fork is None:
            return None
        fork = fork.strip()
        paths = self._run(root, "diff", "--name-only", "--no-renames", "-z", fork, "HEAD")
        messages = self._run(root, "log", "--format=%B", f"{fork}..HEAD")
        if paths is None or messages is None:
            return None
        return Branch(
            pyproject_before=self._run(root, "show", f"{fork}:{PYPROJECT}"),
            pyproject_after=self._run(root, "show", f"HEAD:{PYPROJECT}"),
            paths=tuple(p for p in paths.split("\0") if p),
            messages=messages,
        )


class GitHistory(_Git):
    """Reads unpushed changes with git; keeps reported findings in ``.git/work-flow``."""

    def diffs(self, project_dir: str, base: str) -> Diffs | None:
        """Return the unpushed commits' and the working tree's changes to test files."""
        if self._run(project_dir, "rev-parse", "--verify", "--quiet", "HEAD") is None:
            return None
        start = next(
            (
                ref
                for ref in ("@{upstream}", base)
                if self._run(project_dir, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
            ),
            None,
        )
        log = None
        if start is not None:
            log = self._run(
                project_dir, "log", "-p", *_DIFF, "--reverse", "--format=%x00",
                f"{start}..HEAD", "--", *PATHSPECS,
            )  # fmt: skip
        worktree = self._run(project_dir, "diff", *_DIFF, "HEAD", "--", *PATHSPECS)
        if worktree is None:
            return None
        # Exit 1 means "no file listed" on some git versions and not others, so stdout decides;
        # a failure reads as none listed, and every test-named file is judged.
        listed = self._run(
            project_dir, "grep", "-L", "-z", "--full-name", "-E", TEST_DEFINITION, "--",
            *TEST_NAMED, ok=(0, 1),
        )  # fmt: skip
        without_tests = frozenset(p for p in (listed or "").split("\0") if p)
        return Diffs(log, worktree, without_tests, self._reasons(project_dir, start or "HEAD"))

    def _reasons(self, project_dir: str, base: str) -> Reasons:
        """Read the reasons file in the working tree, at HEAD and at ``base``.

        A version missing from a commit reads as ``""``, one git failed to read as ``None``.
        Without upstream or base, ``base`` is HEAD, as only the working tree is checked.
        """
        worktree, warning = self._worktree_reasons(project_dir)
        return Reasons(
            worktree=worktree,
            committed=self._committed_reasons(project_dir, "HEAD"),
            base=self._committed_reasons(project_dir, base),
            warning=warning,
        )

    def _committed_reasons(self, project_dir: str, rev: str) -> str | None:
        """Read the reasons file at ``rev``: ``""`` if it holds no such file, ``None`` if unreadable.

        ``ls-tree`` lists nothing for a missing path and fails only on a real error, so the two
        are told apart without reading git's messages. Like the working tree's file, a symlink or
        a folder there is unreadable; a submodule there holds no file.
        """
        listed = self._run(project_dir, "ls-tree", "--full-tree", rev, "--", REASONS_PATH)
        if listed is None:
            return None
        mode = listed.split(" ", 1)[0]
        if mode in ("", _GITLINK):
            return ""
        if mode not in _REGULAR_FILE:
            return None
        return self._run(project_dir, "show", f"{rev}:{REASONS_PATH}")

    def _worktree_reasons(self, project_dir: str) -> tuple[str, str | None]:
        """Read the working tree's reasons file, not following a symlink; ``""`` if missing.

        A symlink, a folder or an unreadable file reads as ``""`` with a warning.
        """
        top = self._run(project_dir, "rev-parse", "--show-toplevel")
        if top is None:
            return "", None
        path = Path(top.strip()) / REASONS_PATH
        if path.is_symlink() or path.parent.is_symlink():
            return "", f"test guard: {REASONS_PATH} is a symlink; its reasons are ignored"
        try:
            return path.read_text(encoding="utf-8"), None
        except FileNotFoundError:
            return "", None
        except (OSError, UnicodeDecodeError) as error:
            return "", f"test guard: cannot read {REASONS_PATH} ({error}); its reasons are ignored"

    def _store(self, project_dir: str) -> Path | None:
        git_dir = self._run(project_dir, "rev-parse", "--absolute-git-dir")
        return None if git_dir is None else Path(git_dir.strip()) / _REPORTED

    def reported(self, project_dir: str) -> frozenset[str]:
        """Return the keys of findings already reported."""
        store = self._store(project_dir)
        try:
            return frozenset() if store is None else frozenset(store.read_text().split())
        except OSError:
            return frozenset()

    def record(self, project_dir: str, keys: frozenset[str]) -> None:
        """Add these keys to the reported findings; a failure to write is ignored."""
        store = self._store(project_dir)
        if store is None:
            return
        try:
            store.parent.mkdir(parents=True, exist_ok=True)
            with store.open("a", encoding="utf-8") as file:
                file.writelines(f"{key}\n" for key in sorted(keys))
        except OSError:
            return
