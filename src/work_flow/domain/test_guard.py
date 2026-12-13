"""Test guard: find what the unpushed changes did to existing tests (ADRs 0014 to 0021).

Reads ``git log -p`` of the unpushed commits and ``git diff`` of the working tree. Removing a
test line, adding a skip or deleting a test file is a finding; adding tests never is, even with a
skip on them. Config changes that deselect tests are flags: reported, never blocking.

Comment lines, docstring lines and a ``def`` line whose new signature keeps every old caller
working (old parameters unchanged, new ones only with literal defaults) cannot weaken a test, so
they are no findings, unless they hold a skip. Each is recognised from the hunk and its one line
of context alone; when unsure, the line is judged. One gap: inside a triple-quoted string whose
opening the hunk does not show, lines that look like comments or docstrings (a ``#`` line, a
string right after a ``def`` line) read as such and are no findings.

A ``test_*.py`` or ``*_test.py`` file outside a ``tests/`` folder that holds no test (such as
this module) is not a test file, unless the changes add or remove a test in it. A test is a
``def test*``, a ``class Test*`` or an assigned ``Test*`` name; tests collected under other
names (custom ``python_functions`` or ``python_classes``) are not detected.

A finding with a reason in ``REASONS_PATH`` (``<finding key> <reason>`` per line) does not block
the stop; the push still asks the user, showing the reason under the finding. Only entries new
since the guard's base count, so a reason given on an earlier branch never clears a later change.
A key is path, kind and text: identical removed lines in one file share one key, and one reason
covers them all.
"""

import ast
import codecs
import hashlib
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import PurePosixPath

_CONFIG_NAMES = ("pyproject.toml", "pytest.ini", "setup.cfg", "tox.ini")
CHECK_SCRIPT = "scripts/check.sh"
# Reasons for justified changes to tests, one ``<finding key> <reason>`` line each; committed.
REASONS_PATH = ".work-flow/test-reasons"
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
# After a def or class header line: a one-line docstring, or the opening line of a longer one.
_HEADER = re.compile(r"(?:async\s+)?(?:def|class)\s.*:$")
_DOC_LINE = re.compile(r"""[rRuU]?("{3}|'{3})(?:(?!\1).)*\1$""")
_DOC_OPEN = re.compile(r"""[rRuU]?("{3}|'{3})(?:(?!\1).)*$""")
_QUOTES = ('"""', "'''")
_KEY = re.compile(r"[0-9a-f]{64}")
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
            files[-1][2].append(line)  # context: never judged, and it splits a hunk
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


@dataclass
class _Side:
    """One side (removed or added lines) of a hunk: its lines are consecutive in their file."""

    previous: str = ""  # the side's previous line
    quote: str = ""  # the triple quote of a string still open
    doc: list[int] | None = None  # the lines of that string, when it is a docstring


def _prose(lines: list[str]) -> set[int]:
    """Return the indices of the lines the hunk shows to be comment or docstring lines.

    A docstring is a line starting with a string right after a ``def`` or ``class`` line, changed
    or context; its later lines count only when that opening is in the hunk. A doctest in it, or
    code after its closing quotes, gets it judged as code. A context line ends the hunk and is
    the previous line of both sides of the next; when it leaves a string open, the next lines
    are in it. A ``#`` line in a string opened out of the hunk's sight reads as a comment.
    """
    prose: set[int] = set()
    sides: dict[str, _Side] = {}
    for i, line in enumerate(lines):
        text = line[1:].strip()
        if line[0] in "@ ":
            quote = next((q for q in _QUOTES if text.count(q) % 2), "")
            sides = {sign: _Side(text, quote) for sign in "+-"} if line[0] == " " else {}
            continue
        side = sides.setdefault(line[0], _Side())
        header = _HEADER.match(side.previous)
        if side.quote:
            _in_string(side, i, text, prose)
        elif text.startswith("#") or (header and _DOC_LINE.match(text) and ">>>" not in text):
            prose.add(i)
        elif header and (opening := _DOC_OPEN.match(text)):
            side.quote, side.doc = opening[1], [i]
            prose.add(i)
        else:
            side.quote = next((q for q in _QUOTES if text.count(q) % 2), "")
        side.previous = text
    return prose


def _in_string(side: _Side, i: int, text: str, prose: set[int]) -> None:
    """Read one line inside a triple-quoted string opened earlier on its side of the hunk."""
    count = text.count(side.quote)
    if side.doc is not None:
        side.doc.append(i)
        prose.add(i)
        if ">>>" in text or count > 1 or (count and not text.endswith(side.quote)):
            prose.difference_update(side.doc)
            side.doc = None
    if count % 2:
        side.quote, side.doc = "", None


type _Signature = ast.FunctionDef | ast.AsyncFunctionDef


def _signature(text: str) -> _Signature | None:
    """Parse a line that is a whole ``def`` header, with nothing after its colon."""
    if not text.endswith(":"):
        return None
    try:
        node = ast.parse(f"{text} pass").body[0]
    except (SyntaxError, ValueError):
        return None
    return node if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) else None


def _dump(node: ast.AST | None) -> str:
    return "" if node is None else ast.dump(node)


def _parameters(args: ast.arguments) -> list[list[tuple[str, ast.expr | None]]]:
    """List the positional, then the keyword-only parameters, as (kind and arg, default)."""
    positional = [*args.posonlyargs, *args.args]
    defaults = [None] * (len(positional) - len(args.defaults)) + list(args.defaults)
    only = len(args.posonlyargs)
    return [
        [
            (f"{i < only}{_dump(a)}", d)
            for i, (a, d) in enumerate(zip(positional, defaults, strict=True))
        ],
        [(_dump(a), d) for a, d in zip(args.kwonlyargs, args.kw_defaults, strict=True)],
    ]


def _literal(node: ast.expr | None) -> bool:
    """Tell whether a default is a constant, a signed number or ``()``: it runs no code."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        return isinstance(node.operand, ast.Constant) and type(node.operand.value) in (int, float)
    return isinstance(node, ast.Constant) or (isinstance(node, ast.Tuple) and not node.elts)


def _shape(node: _Signature) -> tuple[object, ...]:
    """Everything about a signature but its named parameters."""
    args = node.args
    return (
        type(node),
        node.name,
        _dump(node.returns),
        _dump(args.vararg),
        _dump(args.kwarg),
        *(_dump(t) for t in node.type_params),
    )


def _keeps_callers(old: _Signature, new: _Signature) -> bool:
    """Tell whether ``new`` keeps every old parameter as it was and adds only defaulted ones.

    New parameters go after the old ones of their kind, with literal defaults. ``*args`` and
    ``**kwargs`` may not be added or changed: they would accept calls that failed before.
    """

    def dumped(params: list[tuple[str, ast.expr | None]]) -> list[tuple[str, str]]:
        return [(arg, _dump(default)) for arg, default in params]

    return _shape(old) == _shape(new) and all(
        dumped(theirs[: len(ours)]) == dumped(ours)
        and all(_literal(default) for _, default in theirs[len(ours) :])
        for ours, theirs in zip(_parameters(old.args), _parameters(new.args), strict=True)
    )


def _kept_signatures(lines: list[str], prose: set[int]) -> set[int]:
    """Return the indices of removed ``def`` lines, and the added ones that keep their callers.

    Each added line pairs with at most one removed line of the same file's diff; an added line
    with a skip on it pairs with none.
    """
    signatures = {
        i: node
        for i, line in enumerate(lines)
        if line[0] in "+-"
        and i not in prose
        and not (line[0] == "+" and _SKIP.search(line))
        and (node := _signature(line[1:].strip()))
    }
    kept: set[int] = set()
    for i, old in signatures.items():
        if lines[i][0] != "-":
            continue
        pairs = (j for j in signatures if lines[j][0] == "+" and j not in kept)
        j = next((j for j in pairs if _keeps_callers(old, signatures[j])), None)
        if j is not None:
            kept |= {i, j}
    return kept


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


@dataclass
class _Lines:
    """One file's changed lines, sorted."""

    judged: list[tuple[str, str]]  # (sign, text) of lines that may weaken or restore a test
    restoring: list[str]  # added lines that cannot weaken a test, but may restore a removed one
    new_skips: list[tuple[Finding, list[str]]]
    flags: list[Finding]
    kept: list[str]  # names whose def line changed to a signature that keeps its callers


def _read_lines(path: str, lines: list[str], *, judge: bool) -> _Lines:
    """Sort one file's changed lines: to judge, to restore only, skips on new tests, flags.

    A skip on a new test (never in a conftest, which reaches other tests) comes with the names
    the test defines, to tell a test moved or re-added from one that is new.
    """
    inside = {} if PurePosixPath(path).name == "conftest.py" else _new_definitions(lines)
    prose = _prose(lines) if judge else set()
    harmless = prose | _kept_signatures(lines, prose) if judge else set()
    out = _Lines([], [], [], [], [])
    for i, line in enumerate(lines):
        sign, text = line[0], line[1:].strip()
        if sign in "@ ":
            continue
        conftest = PurePosixPath(path).name == "conftest.py"
        if (_is_config(path) and _CONFIG.search(text)) or (conftest and "collect_ignore" in text):
            out.flags.append(Finding(path, Kind.CONFIG, f"{sign}{text}"))
        if not judge or _IGNORED.match(text):
            continue
        if i in harmless and sign == "+" and not _SKIP.search(text):
            out.restoring.append(text)
        elif i in harmless and sign == "-":
            if i not in prose and (match := _DEF.match(text)):
                out.kept.append(match[2])
        elif i in inside and inside[i].test and sign == "+" and _SKIP.search(text):
            out.new_skips.append((Finding(path, Kind.SKIP, text), inside[i].names))
        else:
            out.judged.append((sign, text))
    return out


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
    kept: set[tuple[str, str]] = set()  # a def line changed but kept: the test is not new
    for diff in diffs:
        removed: Counter[Finding] = Counter()
        added: list[Finding] = []
        new_skips: list[tuple[Finding, list[str]]] = []
        for old, new, lines in _files(diff):
            path = new or old or ""
            judge = _holds_tests(path, without_tests, defining)
            read = _read_lines(path, lines, judge=judge)
            for sign, text in read.judged:
                _judge(path, sign, text, removed, added)
            added += (Finding(path, Kind.REMOVED, text) for text in read.restoring)
            kept.update((path, name) for name in read.kept)
            new_skips += read.new_skips
            flags.update(dict.fromkeys(read.flags))
            if new is None and old is not None and _holds_tests(old, without_tests, defining):
                removed[Finding(old, Kind.DELETED, "")] += 1
            if old is None and new is not None:
                added.append(Finding(new, Kind.DELETED, ""))
        gone = kept | {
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


def _entries(text: str) -> dict[str, str]:
    """Read ``<finding key> <reason>`` lines; any other line (a ``#`` comment) is skipped."""
    entries: dict[str, str] = {}
    for line in text.splitlines():
        key, _, reason = line.strip().partition(" ")
        if _KEY.fullmatch(key):
            entries[key] = reason.strip()
    return entries


def parse_reasons(text: str, *, base: str = "") -> dict[str, str]:
    """Return the reasons in ``text`` whose key is not in ``base``, the file at the guard's base.

    A line without a reason, or whose first word is not a finding key, gives none.
    """
    old = _entries(base)
    return {key: reason for key, reason in _entries(text).items() if reason and key not in old}


def _reasons(findings: tuple[Finding, ...], reasons: Mapping[str, str]) -> dict[Finding, str]:
    """Match each finding to its reason; a deleted file's reason covers its removed lines."""
    matched: dict[Finding, str] = {}
    for f in findings:
        reason = reasons.get(f.key)
        if reason is None and f.kind is Kind.REMOVED:
            deleted = Finding(f.path, Kind.DELETED, "")
            reason = reasons.get(deleted.key) if deleted in findings else None
        if reason is not None:
            matched[f] = reason
    return matched


def _shown(findings: tuple[Finding, ...]) -> list[Finding]:
    """Pick the findings to list: a deleted file is one line, not one per removed line."""
    deleted = {f.path for f in findings if f.kind is Kind.DELETED}
    return [f for f in findings if f.kind is not Kind.REMOVED or f.path not in deleted]


def _listing(findings: tuple[Finding, ...], reasons: Mapping[Finding, str] | None = None) -> str:
    """One line per finding, each followed by its reason when it has one."""
    reasons = reasons or {}
    return "\n".join(
        f"  {f}" + (f"\n    reason: {reasons[f]}" if f in reasons else "") for f in _shown(findings)
    )


def _notice_key(shown: tuple[Finding, ...], reasons: Mapping[Finding, str]) -> str:
    """Return the identity of one listing with its reasons, so a notice is shown only once.

    Like finding keys, notice keys never expire: the reported file only grows, and a set
    shown once on a branch stays silent even if it comes back later. Accepted, as it is small.
    """
    keys = "\0".join(sorted(f.key + (f"\1{reasons[f]}" if f in reasons else "") for f in shown))
    return hashlib.sha256(f"notice\0{keys}".encode()).hexdigest()


def on_stop(
    found: Review, *, reported: frozenset[str], reasons: Mapping[str, str] | None = None
) -> tuple[Verdict, frozenset[str]]:
    """Block once on findings not yet reported; return the verdict and the keys to record.

    Each finding blocks at most once, so a stop that follows a blocked stop is still judged:
    it cannot loop, and a test weakened while fixing the last block is caught. A finding with
    a reason (see ``parse_reasons``) does not block and is not recorded: if its reason goes
    before it ever blocked, it blocks then. One that blocked once never blocks again, with or
    without a reason. The user's notice is shown once per set of findings, flags and reasons,
    again only when that set changes.
    """
    explained = _reasons(found.findings, reasons or {})
    new = tuple(f for f in found.findings if f.key not in reported and f not in explained)
    if new:
        entries = "\n".join(f"  {f.key} <why this change is right>" for f in _shown(new))
        message = (
            "test guard: these changes weaken existing tests:\n"
            f"{_listing(new)}\n"
            "Please restore these lines. If a change is right (test data, or a rewrite the task "
            f"asks for), add its line to {REASONS_PATH} with your reason and commit it with the "
            f"change; the user still approves the push:\n{entries}\n"
            "Otherwise stop and tell the user which test you changed and why."
        )
        return Verdict(allow=False, message=message), frozenset(f.key for f in new)
    shown = found.findings + found.flags
    notice_key = _notice_key(shown, explained)
    if not shown or notice_key in reported:
        return Verdict(allow=True), frozenset()
    notice = f"test guard: changes to tests on this branch:\n{_listing(shown, explained)}"
    return Verdict(allow=True, notice=notice), frozenset({notice_key})


def on_push(found: Review, *, reasons: Mapping[str, str] | None = None) -> str | None:
    """Return why the user should approve this push, or ``None`` when nothing was found.

    Findings with a reason still ask; the reason is listed under its finding.
    """
    shown = found.findings + found.flags
    if not shown:
        return None
    return (
        "test guard: this push changes existing tests or their configuration:\n"
        f"{_listing(shown, _reasons(found.findings, reasons or {}))}\n"
        "Approve only if these changes are intended."
    )
