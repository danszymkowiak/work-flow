"""Git queries for the test guard, through the ``git`` command."""

import subprocess
import time
from collections.abc import Iterator
from pathlib import Path

from work_flow.domain.decision_check import PYPROJECT, Branch
from work_flow.domain.test_guard import PATHSPECS, REASONS_PATH, TEST_DEFINITION, TEST_NAMED
from work_flow.domain.tool_config import CONFIG_FILES
from work_flow.domain.type_guard import REASONS_PATH as TYPE_REASONS_PATH
from work_flow.domain.type_guard import Snapshot
from work_flow.workflows.guard_tests import Diffs, Reasons
from work_flow.workflows.guard_types import Changes

# Fixed prefixes and root-relative paths, whatever the user's diff config says.
_DIFF = (
    "-w", "-U1", "--inter-hunk-context=0", "-M", "--no-color", "--no-ext-diff", "--no-textconv",
    "--src-prefix=a/", "--dst-prefix=b/", "--no-relative",
)  # fmt: skip
_REPORTED = Path("work-flow") / "reported"
_STOP_BLOCKS = "stop-blocks"  # beside the reported findings: "<session> <count>" lines
_SESSIONS_KEPT = 20
# Written and removed by the endlesstask skill; in the git folder, so it is never committed.
HANDOFF = Path("work-flow") / "handoff"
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

    def _reasons(self, project_dir: str, base: str, file: str = REASONS_PATH, guard: str = "test guard") -> Reasons:
        """Read a guard's reasons file in the working tree, at HEAD and at ``base``.

        A version missing from a commit reads as ``""``, one git failed to read as ``None``.
        Without upstream or base, ``base`` is HEAD, as only the working tree is checked.
        """
        worktree, warning = self._worktree_reasons(project_dir, file, guard)
        return Reasons(
            worktree=worktree,
            committed=self._committed_reasons(project_dir, "HEAD", file),
            base=self._committed_reasons(project_dir, base, file),
            warning=warning,
        )

    def _committed_reasons(self, project_dir: str, rev: str, file: str) -> str | None:
        """Read the reasons file at ``rev``: ``""`` if it holds no such file, ``None`` if unreadable.

        ``ls-tree`` lists nothing for a missing path and fails only on a real error, so the two
        are told apart without reading git's messages. Like the working tree's file, a symlink or
        a folder there is unreadable; a submodule there holds no file.
        """
        listed = self._run(project_dir, "ls-tree", "--full-tree", rev, "--", file)
        if listed is None:
            return None
        mode = listed.split(" ", 1)[0]
        if mode in ("", _GITLINK):
            return ""
        if mode not in _REGULAR_FILE:
            return None
        return self._run(project_dir, "show", f"{rev}:{file}")

    def _worktree_reasons(self, project_dir: str, file: str, guard: str) -> tuple[str, str | None]:
        """Read the working tree's reasons file, not following a symlink; ``""`` if missing.

        A symlink, a folder or an unreadable file reads as ``""`` with a warning.
        """
        top = self._run(project_dir, "rev-parse", "--show-toplevel")
        if top is None:
            return "", None
        path = Path(top.strip()) / file
        if path.is_symlink() or path.parent.is_symlink():
            return "", f"{guard}: {file} is a symlink; its reasons are ignored"
        try:
            return path.read_text(encoding="utf-8"), None
        except FileNotFoundError:
            return "", None
        except (OSError, UnicodeDecodeError) as error:
            return "", f"{guard}: cannot read {file} ({error}); its reasons are ignored"

    def _state(self, project_dir: str, path: Path) -> Path | None:
        """Return where ``path`` is in the project's git folder, or ``None`` without one."""
        git_dir = self._run(project_dir, "rev-parse", "--absolute-git-dir")
        return None if git_dir is None else Path(git_dir.strip()) / path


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


class GitChanges(_Git):
    """Reads the Python and tool configuration files a branch changed, whole, before and after."""

    def changes(self, project_dir: str, base: str, *, worktree: bool) -> Changes | None:
        """Return the changes since the merge base with ``base``, or ``None`` without git or a commit.

        ``worktree``: compare with the files on disk, untracked ones included, instead of HEAD.
        Without ``base`` the start is the merge base with the upstream or the remote's main branch, or
        HEAD, and ``based`` is false. Paths are relative to
        ``project_dir``, and only files below it are read.
        """
        if self._run(project_dir, "rev-parse", "--verify", "--quiet", "HEAD") is None:
            return None
        fork = self._run(project_dir, "merge-base", base, "HEAD")
        others = (self._run(project_dir, "merge-base", ref, "HEAD") for ref in ("@{upstream}", "origin/HEAD"))
        start = (fork or next((other for other in others if other), "HEAD")).strip()
        paths = self._changed(project_dir, start, worktree=worktree)
        if paths is None:
            return None
        before = self._at(project_dir, start, paths)
        after = _on_disk(project_dir, paths) if worktree else self._at(project_dir, "HEAD", paths)
        if before is None or after is None:
            return None
        return Changes(
            Snapshot(before, after),
            self._reasons(project_dir, start, TYPE_REASONS_PATH, "type guard"),
            based=fork is not None,
        )

    def _changed(self, project_dir: str, start: str, *, worktree: bool) -> list[str] | None:
        """List the changed files, and with a changed config file those beside and above it."""
        specs = ("--", "*.py", "*.pyi", *(f":(glob)**/{name}" for name in CONFIG_FILES))
        end = () if worktree else ("HEAD",)
        listed = self._run(project_dir, "diff", "--name-only", "--no-renames", "--relative", "-z", start, *end, *specs)
        if listed is None:
            return None
        if worktree:
            others = self._run(project_dir, "ls-files", "--others", "--exclude-standard", "-z", *specs)
            listed += others or ""
        paths = {path for path in listed.split("\0") if path}
        for path in tuple(paths):
            if Path(path).name in CONFIG_FILES:
                paths |= {(above / name).as_posix() for above in Path(path).parents for name in CONFIG_FILES}
        return sorted(paths)

    def _at(self, project_dir: str, rev: str, paths: list[str]) -> dict[str, str] | None:
        """Read files at ``rev`` in one git process; one that is missing there is left out."""
        prefix = self._run(project_dir, "rev-parse", "--show-prefix")
        if prefix is None:
            return None
        # A name holding a newline cannot be asked for by line; such a file is not read.
        asked = [path for path in paths if "\n" not in path]
        request = "".join(f"{rev}:{prefix.strip()}{path}\n" for path in asked)
        output = self._batch(project_dir, request)
        return None if output is None else dict(_blobs(output, asked))

    def _batch(self, project_dir: str, request: str) -> bytes | None:
        if self._git is None:
            return None
        try:
            result = subprocess.run(  # noqa: S603 - fixed git arguments, no shell
                [self._git, "-C", project_dir, "cat-file", "--batch"],
                input=request.encode(),
                capture_output=True,
                check=False,
            )
        except OSError:
            return None
        return result.stdout if result.returncode == 0 else None


def _blobs(output: bytes, paths: list[str]) -> Iterator[tuple[str, str]]:
    """Split ``cat-file --batch`` output: ``<id> blob <size>``, the content and a newline per file."""
    position = 0
    for path in paths:
        end = output.index(b"\n", position)
        header = output[position:end].rsplit(b" ", 2)
        position = end + 1
        if header[-1] == b"missing":
            continue
        size = int(header[-1])
        if header[-2] == b"blob":
            yield path, output[position : position + size].decode("utf-8-sig", "replace")
        position += size + 1


def _on_disk(project_dir: str, paths: list[str]) -> dict[str, str]:
    """Read files from the working tree; a missing or unreadable one is left out."""
    found: dict[str, str] = {}
    for path in paths:
        try:
            found[path] = (Path(project_dir) / path).read_bytes().decode("utf-8-sig", "replace")
        except OSError:
            continue
    return found


def _counts(path: Path) -> list[tuple[str, int]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    pairs = [line.rpartition(" ") for line in lines]
    return [(name, int(count)) for name, _, count in pairs if name and count.isdecimal()]


class GitHandoff(_Git):
    """Reads the marker that says a subagent is working in the project's tree."""

    def age(self, project_dir: str) -> float | None:
        """Return the seconds since the marker was written, or ``None`` when there is none to read."""
        marker = self._state(project_dir, HANDOFF)
        try:
            return None if marker is None else time.time() - marker.stat().st_mtime
        except OSError:  # missing or unreadable: the stop is checked as usual
            return None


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

    def _store(self, project_dir: str) -> Path | None:
        return self._state(project_dir, _REPORTED)

    def reported(self, project_dir: str) -> frozenset[str]:
        """Return the keys of findings already reported."""
        store = self._store(project_dir)
        try:
            return frozenset() if store is None else frozenset(store.read_text().split())
        except OSError:
            return frozenset()

    def stop_blocks(self, project_dir: str, session: str) -> int:
        """Return how often in a row this session's stop was blocked, as far as is known."""
        store = self._store(project_dir)
        if store is None:
            return 0
        return dict(_counts(store.with_name(_STOP_BLOCKS))).get(session, 0)

    def set_stop_blocks(self, project_dir: str, session: str, count: int) -> bool:
        """Remember the count for this session, and those of the last few others; tell if it was kept."""
        store = self._store(project_dir)
        if store is None:
            return False
        path = store.with_name(_STOP_BLOCKS)
        others = [(name, n) for name, n in _counts(path) if name != session]
        kept = [*others, (session, count)][-_SESSIONS_KEPT:]
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("".join(f"{name} {n}\n" for name, n in kept), encoding="utf-8")
        except OSError:
            return False
        return True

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
