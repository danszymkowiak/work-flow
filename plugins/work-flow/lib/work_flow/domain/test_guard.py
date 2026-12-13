"""Test guard: find what the unpushed changes did to existing tests (ADRs 0014, 0017).

Reads ``git log -p`` of the unpushed commits and ``git diff`` of the working tree. Removing a
test line, adding a skip or deleting a test file is a finding; adding tests never is. Config
changes that deselect tests are flags: reported, never blocking.
"""

import codecs
import hashlib
import re
from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from pathlib import PurePosixPath

_CONFIG_NAMES = ("pyproject.toml", "pytest.ini", "setup.cfg", "tox.ini")
CHECK_SCRIPT = "scripts/check.sh"
# ``top``: relative to the repository root, wherever git runs from.
PATHSPECS = (
    *(f":(top,glob)**/{p}" for p in ("tests/**", "test_*.py", "*_test.py", "conftest.py")),
    *(f":(top,glob)**/{name}" for name in _CONFIG_NAMES),
    f":(top){CHECK_SCRIPT}",
)
_TEST_NAME = re.compile(r"^test_.*\.py$|^.*_test\.py$|^conftest\.py$")
_IGNORED = re.compile(r"^\s*(?:$|import\s|from\s\S+\s+import\s)")
_SKIP = re.compile(r"pytest\.mark\.(?:skip|skipif|xfail)\b|pytest\.(?:skip|xfail)\(|unittest\.skip")
_PUSH = re.compile(r"\bgit\b[^\n;&|]*\bpush\b")
_CONFIG = re.compile(r"addopts|deselect|(?:^|[\s'\"])-k\b|fail_under|collect_ignore|skip")


class Kind(StrEnum):
    """What was done to a test."""

    REMOVED = "removed"
    SKIP = "skip added"
    DELETED = "file deleted"
    CONFIG = "config changed"


@dataclass(frozen=True)
class Finding:
    """One change to existing tests, or to the configuration that selects them."""

    path: str
    kind: Kind
    text: str

    @property
    def key(self) -> str:
        """A stable identity, so a finding is reported only once."""
        return hashlib.sha256(f"{self.path}\0{self.kind}\0{self.text}".encode()).hexdigest()

    def __str__(self) -> str:
        return f"{self.path}: {self.kind}" + (f": {self.text}" if self.text else "")


@dataclass(frozen=True)
class Review:
    """Findings block (at stop, once); flags are only shown."""

    findings: tuple[Finding, ...]
    flags: tuple[Finding, ...]


@dataclass(frozen=True)
class Verdict:
    """Whether to go ahead; ``message`` is for the agent, ``notice`` for the user."""

    allow: bool
    message: str | None = None
    notice: str | None = None


def is_test_path(path: str) -> bool:
    """Tell whether a path is a test file: in ``tests/``, ``test_*.py``, ``*_test.py``, conftest."""
    parts = PurePosixPath(path).parts
    return "tests" in parts[:-1] or bool(parts and _TEST_NAME.match(parts[-1]))


def is_push(command: str) -> bool:
    """Tell whether a shell command may run ``git push`` (a false alarm only asks the user)."""
    return bool(_PUSH.search(command))


def _is_config(path: str) -> bool:
    return path == CHECK_SCRIPT or PurePosixPath(path).name in _CONFIG_NAMES


def _header_path(raw: str) -> str | None:
    """Read the path from a ``---``/``+++`` line: git quotes odd names, tabs end spaced ones."""
    raw = raw.removesuffix("\t")
    if raw == "/dev/null":
        return None
    if len(raw) > 1 and raw[0] == raw[-1] == '"':
        try:
            raw = codecs.escape_decode(raw[1:-1].encode())[0].decode("utf-8", "replace")
        except ValueError:
            raw = raw[1:-1]
    return raw[2:]


def _files(diff: str) -> list[tuple[str | None, str | None, list[str]]]:
    """Split one diff into (old path, new path, hunk lines) per file."""
    files: list[tuple[str | None, str | None, list[str]]] = []
    in_header = False
    old: str | None = None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            in_header, old = True, None
        elif in_header and line.startswith("--- "):
            old = _header_path(line[4:])
        elif in_header and line.startswith("+++ "):
            files.append((old, _header_path(line[4:]), []))
        elif line.startswith("@@"):
            in_header = False
        elif files and not in_header and line[:1] in ("+", "-"):
            files[-1][2].append(line)
    return files


def _judge(
    path: str, sign: str, text: str, removed: Counter[Finding], added: list[Finding]
) -> None:
    """Sort one changed test line: a removal or an added skip weakens; the rest may restore."""
    skip = bool(_SKIP.search(text))
    if sign == "-" and skip:
        added.append(Finding(path, Kind.SKIP, text))  # removing a skip clears an added one
    elif sign == "-":
        removed[Finding(path, Kind.REMOVED, text)] += 1
    elif skip:
        removed[Finding(path, Kind.SKIP, text)] += 1
    else:
        added.append(Finding(path, Kind.REMOVED, text))


def review(log: str, worktree: str) -> Review:
    """Judge the commits in ``log`` (oldest first, split by NUL) and then the working tree."""
    pending: Counter[Finding] = Counter()
    flags: dict[Finding, None] = {}
    for diff in [*log.split("\x00"), worktree]:
        removed: Counter[Finding] = Counter()
        added: list[Finding] = []
        for old, new, lines in _files(diff):
            path = new or old or ""
            for line in lines:
                sign, text = line[0], line[1:].strip()
                if (_is_config(path) and _CONFIG.search(text)) or "collect_ignore" in text:
                    flags[Finding(path, Kind.CONFIG, f"{sign}{text}")] = None
                if is_test_path(path) and not _IGNORED.match(text):
                    _judge(path, sign, text, removed, added)
            if new is None and old is not None and is_test_path(old):
                removed[Finding(old, Kind.DELETED, "")] += 1
            if old is None and new is not None:
                added.append(Finding(new, Kind.DELETED, ""))
        pending.update(removed)
        for finding in added:
            if pending[finding] > 0:
                pending[finding] -= 1
    return Review(tuple(f for f, n in pending.items() if n > 0), tuple(flags))


def _listing(findings: tuple[Finding, ...]) -> str:
    """One line per finding; a deleted file is one line, not one per removed line."""
    deleted = {f.path for f in findings if f.kind is Kind.DELETED}
    shown = (f for f in findings if f.kind is not Kind.REMOVED or f.path not in deleted)
    return "\n".join(f"  {f}" for f in shown)


def on_stop(found: Review, *, reported: frozenset[str]) -> tuple[Verdict, frozenset[str]]:
    """Block once on findings not yet reported; return the verdict and the keys to record.

    Each finding blocks at most once, so a stop that follows a blocked stop is still judged:
    it cannot loop, and a test weakened while fixing the last block is caught.
    """
    new = tuple(f for f in found.findings if f.key not in reported)
    record = frozenset(f.key for f in new)
    if new:
        message = (
            "test guard: these changes weaken existing tests:\n"
            f"{_listing(new)}\n"
            "Please restore these lines, or stop and tell the user which test you changed and why."
        )
        return Verdict(allow=False, message=message), record
    shown = found.findings + found.flags
    notice = f"test guard: changes to tests on this branch:\n{_listing(shown)}" if shown else None
    return Verdict(allow=True, notice=notice), record


def on_push(found: Review) -> str | None:
    """Return why the user should approve this push, or ``None`` when nothing was found."""
    shown = found.findings + found.flags
    if not shown:
        return None
    return (
        "test guard: this push changes existing tests or their configuration:\n"
        f"{_listing(shown)}\nApprove only if these changes are intended."
    )
