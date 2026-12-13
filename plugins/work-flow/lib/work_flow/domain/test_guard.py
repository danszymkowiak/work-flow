"""Test guard: find what the unpushed changes did to existing tests (ADRs 0014, 0017).

Reads ``git log -p`` of the unpushed commits and ``git diff`` of the working tree. Removing a
test line, adding a skip or deleting a test file is a finding; adding tests never is, even with a
skip on them. Config changes that deselect tests are flags: reported, never blocking.

A ``test_*.py`` or ``*_test.py`` file outside a ``tests/`` folder that holds no test (such as
this module) is not a test file, unless the changes add or remove a test in it. A test is a
``def test*``, a ``class Test*`` or an assigned ``Test*`` name; tests collected under other
names (custom ``python_functions`` or ``python_classes``) are not detected.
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
# Files named like tests: the ones that may hold no test (listed with ``git grep -L``).
TEST_NAMED = tuple(f":(top,glob)**/{p}" for p in ("test_*.py", "*_test.py"))
# A line that defines a test, for ``git grep -E`` (POSIX) and here.
# An assigned ``Test*`` name counts too: a test class made by a factory (Hypothesis's TestCase).
TEST_DEFINITION = (
    r"^[[:space:]]*((async[[:space:]]+)?def[[:space:]]+test|class[[:space:]]+Test"
    r"|Test[[:alnum:]_]*[[:space:]]*=([^=]|$))"
)
_TEST_DEFINITION = re.compile(r"\s*(?:(?:async\s+)?def\s+test|class\s+Test|Test\w*\s*=(?:[^=]|$))")
_TEST_NAME = re.compile(r"^test_.*\.py$|^.*_test\.py$|^conftest\.py$")
_IGNORED = re.compile(r"^\s*(?:$|import\s|from\s\S+\s+import\s)")
_SKIP = re.compile(r"pytest\.mark\.(?:skip|skipif|xfail)\b|pytest\.(?:skip|xfail)\(|unittest\.skip")
_DEF = re.compile(r"(?:async\s+)?(def|class)\s+(\w+)")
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
        elif files and line.startswith("@@"):
            in_header = False
            files[-1][2].append("@")  # a hunk boundary
        elif files and not in_header and line[:1] in ("+", "-"):
            files[-1][2].append(line)
        elif files and not in_header and line[:1] == " ":
            files[-1][2].append("@")  # a context line splits a hunk like a boundary
    return files


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


@dataclass
class _Definition:
    """A definition added whole in one hunk: the names it defines, and whether it is a test.

    A test is ``def test*``, or ``class Test*`` whose methods are all ``test*``.
    """

    names: list[str]
    test: bool
    is_class: bool


def _new_definitions(lines: list[str]) -> dict[int, _Definition]:
    """Map each added line inside a definition added whole in its hunk to that definition.

    A definition is its decorators, its ``def`` or ``class`` line and the lines indented below
    it, all added in one hunk.
    """
    inside: dict[int, _Definition] = {}
    start: int | None = None  # the first line of a run of added decorators
    body: tuple[_Definition, int] | None = None  # the definition and its indent
    for i, line in enumerate(lines):
        text = line[1:]
        if line[0] != "+":
            start = body = None
            continue
        match = _DEF.match(text.lstrip())
        if body is not None and (not text.strip() or _indent(text) > body[1]):
            inside[i] = body[0]
            if match:
                body[0].names.append(match[2])
                if body[0].is_class and match[1] == "def" and not match[2].startswith("test"):
                    body[0].test = False
            continue
        body = None
        if match:
            is_class = match[1] == "class"
            test = match[2].startswith("Test" if is_class else "test")
            body = (_Definition([match[2]], test, is_class), _indent(text))
            for j in range(i if start is None else start, i + 1):
                inside[j] = body[0]
            start = None
        elif start is None and text.lstrip().startswith("@"):
            start = i
    return inside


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


def _holds_tests(path: str, without_tests: frozenset[str], defining: set[str]) -> bool:
    """Tell whether to judge a path as a test file.

    A test-named file outside a ``tests/`` folder that holds no test now is not one, unless the
    changes add or remove a test in it (emptying a test file of its tests stays a finding).
    """
    if not is_test_path(path):
        return False
    if path not in without_tests or path in defining:
        return True
    return "tests" in PurePosixPath(path).parts[:-1]


def _read_lines(
    path: str, lines: list[str], *, judge: bool
) -> tuple[list[tuple[str, str]], list[tuple[Finding, list[str]]], list[Finding]]:
    """Sort one file's changed lines: (sign, text) to judge, skips on new tests, config flags.

    A skip on a new test (never in a conftest, which reaches other tests) comes with the names
    the test defines, to tell a test moved or re-added from one that is new.
    """
    inside = {} if PurePosixPath(path).name == "conftest.py" else _new_definitions(lines)
    judged: list[tuple[str, str]] = []
    new_skips: list[tuple[Finding, list[str]]] = []
    flags: list[Finding] = []
    for i, line in enumerate(lines):
        sign, text = line[0], line[1:].strip()
        if sign == "@":
            continue
        conftest = PurePosixPath(path).name == "conftest.py"
        if (_is_config(path) and _CONFIG.search(text)) or (conftest and "collect_ignore" in text):
            flags.append(Finding(path, Kind.CONFIG, f"{sign}{text}"))
        if not judge or _IGNORED.match(text):
            continue
        if i in inside and inside[i].test and sign == "+" and _SKIP.search(text):
            new_skips.append((Finding(path, Kind.SKIP, text), inside[i].names))
        else:
            judged.append((sign, text))
    return judged, new_skips, flags


def review(log: str, worktree: str, without_tests: frozenset[str] = frozenset()) -> Review:
    """Judge the commits in ``log`` (oldest first, split by NUL) and then the working tree.

    ``without_tests``: test-named files that hold no test now (see ``_holds_tests``).
    """
    diffs = [*log.split("\x00"), worktree]
    defining = {
        path
        for diff in diffs
        for old, new, lines in _files(diff)
        for path in (old, new)
        if path and any(line[0] in "+-" and _TEST_DEFINITION.match(line[1:]) for line in lines)
    }
    pending: Counter[Finding] = Counter()
    flags: dict[Finding, None] = {}
    for diff in diffs:
        removed: Counter[Finding] = Counter()
        added: list[Finding] = []
        new_skips: list[tuple[Finding, list[str]]] = []
        for old, new, lines in _files(diff):
            path = new or old or ""
            judge = _holds_tests(path, without_tests, defining)
            judged, skips, config = _read_lines(path, lines, judge=judge)
            for sign, text in judged:
                _judge(path, sign, text, removed, added)
            new_skips += skips
            flags.update(dict.fromkeys(config))
            if new is None and old is not None and _holds_tests(old, without_tests, defining):
                removed[Finding(old, Kind.DELETED, "")] += 1
            if old is None and new is not None:
                added.append(Finding(new, Kind.DELETED, ""))
        gone = {
            (f.path, match[2])
            for f, n in (removed + pending).items()
            if n > 0 and f.kind is Kind.REMOVED and (match := _DEF.match(f.text))
        }
        for skip, names in new_skips:  # a test moved or re-added is not new
            if any((skip.path, name) in gone for name in names):
                removed[skip] += 1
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


def _notice_key(shown: tuple[Finding, ...]) -> str:
    """Return the identity of one listing, so the same notice is shown only once.

    Like finding keys, notice keys never expire: the reported file only grows, and a set
    shown once on a branch stays silent even if it comes back later. Accepted, as it is small.
    """
    keys = "\0".join(sorted(f.key for f in shown))
    return hashlib.sha256(f"notice\0{keys}".encode()).hexdigest()


def on_stop(found: Review, *, reported: frozenset[str]) -> tuple[Verdict, frozenset[str]]:
    """Block once on findings not yet reported; return the verdict and the keys to record.

    Each finding blocks at most once, so a stop that follows a blocked stop is still judged:
    it cannot loop, and a test weakened while fixing the last block is caught. The user's
    notice is shown once per set of findings and flags, again only when that set changes.
    """
    new = tuple(f for f in found.findings if f.key not in reported)
    if new:
        message = (
            "test guard: these changes weaken existing tests:\n"
            f"{_listing(new)}\n"
            "Please restore these lines, or stop and tell the user which test you changed and why."
        )
        return Verdict(allow=False, message=message), frozenset(f.key for f in new)
    shown = found.findings + found.flags
    if not shown or _notice_key(shown) in reported:
        return Verdict(allow=True), frozenset()
    notice = f"test guard: changes to tests on this branch:\n{_listing(shown)}"
    return Verdict(allow=True, notice=notice), frozenset({_notice_key(shown)})


def on_push(found: Review) -> str | None:
    """Return why the user should approve this push, or ``None`` when nothing was found."""
    shown = found.findings + found.flags
    if not shown:
        return None
    return (
        "test guard: this push changes existing tests or their configuration:\n"
        f"{_listing(shown)}\nApprove only if these changes are intended."
    )
