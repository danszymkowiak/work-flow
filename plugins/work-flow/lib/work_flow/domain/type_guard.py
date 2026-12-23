"""Type guard: find the type checks a change switched off instead of satisfying.

Compares whole files before and after, not diff lines: comments are read with ``tokenize``, so
``# type: ignore`` inside a string is no finding, and one already on a line that was edited is not
new. Code moved from one file to another keeps its ignores. The mypy and ruff settings are parsed
and compared by meaning, so tightening or reordering them is no finding.

A finding with a reason in ``REASONS_PATH`` passes; the owner approves each reason.
"""

import ast
import io
import re
import tokenize
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from enum import StrEnum

from work_flow.domain.test_guard import Finding, Verdict
from work_flow.domain.tool_config import loosened_settings, only_tightens

REASONS_PATH = ".work-flow/type-reasons"
TYPE_RULES = ("ANN401", "PGH003", "TID251")
_IGNORE = re.compile(r"#\s*(type|pyright):\s*ignore\b(?:\[([^\]]*)\])?")
_FILE_SETTING = re.compile(r"#\s*(mypy|pyright(?!:\s*ignore\b)):\s*(\S.*)")
_PYRIGHT_STRICTER = re.compile(r"strict|report\w+\s*=\s*(?:true|error)")
_ESCAPE_TEXT = re.compile(r"\b(cast)\(|@(?:\w+\.)?(no_type_check)\b")
_NOQA = re.compile(r"#\s*(?:(?:ruff|flake8):\s*)?noqa\b(?::\s*([A-Z]+[0-9]*(?:[\s,]+[A-Z]+[0-9]+)*))?", re.IGNORECASE)
_RUFF_BLOCK = re.compile(r"#\s*ruff:\s*(?:disable|ignore|file-ignore)\[([^\]]*)\]")
_TYPING = ("typing", "typing_extensions")
_ESCAPES = ("cast", "no_type_check")


class Kind(StrEnum):
    """How a type check was switched off."""

    IGNORE = "ignore added"
    CAST = "cast added"
    CONFIG = "config loosened"


@dataclass(frozen=True)
class Snapshot:
    """The changed Python and tool configuration files, by path, before and after.

    A file absent on one side was added or deleted.
    """

    before: Mapping[str, str]
    after: Mapping[str, str]


@dataclass(frozen=True)
class _Mark:
    """One suppressed check: ``unit`` names what is suppressed, ``text`` is its source line."""

    kind: Kind
    unit: str
    text: str


def is_python(path: str) -> bool:
    """Tell whether a path is Python source or a stub."""
    return path.endswith((".py", ".pyi"))


def _comments(source: str) -> Iterator[tuple[str, str]]:
    """Yield each comment with its line; a file that does not tokenize is read line by line."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, SyntaxError):
        for line in source.splitlines():
            if "#" in line:
                yield line[line.index("#") :], line.strip()
        return
    for token in tokens:
        if token.type == tokenize.COMMENT:
            yield token.string, token.line.strip()


def _codes(listed: str) -> list[str]:
    return [code for code in re.split(r"[\s,]+", listed) if code]


def _units(comment: str) -> Iterator[str]:
    """Name each check a comment suppresses; a bare ignore is a unit of its own."""
    for match in _IGNORE.finditer(comment):
        for code in _codes(match[2] or "") or ["everything"]:
            yield f"{match[1]}: ignore {code}"
    if (setting := _FILE_SETTING.search(comment)) and not _stricter(setting[1], setting[2]):
        yield f"{setting[1]}: {setting[2]}"
    if noqa := _NOQA.search(comment):
        codes = [code.upper() for code in _codes(noqa[1] or "")]
        if not codes:
            yield "noqa everything"
        yield from (f"noqa {code}" for code in codes if _is_type_rule(code))
    if block := _RUFF_BLOCK.search(comment):
        yield from (f"noqa {code}" for code in _codes(block[1]) if _is_type_rule(code))


def _stricter(tool: str, settings: str) -> bool:
    if tool == "mypy":
        return only_tightens(settings)
    return all(_PYRIGHT_STRICTER.fullmatch(part.strip()) for part in settings.split(","))


def _is_type_rule(code: str) -> bool:
    return any(rule.startswith(code) for rule in TYPE_RULES)


def _escapes(source: str) -> Iterator[tuple[str, int]]:
    """Yield each use of ``typing.cast`` or ``typing.no_type_check``, under any alias, with its line.

    A file this Python cannot parse (newer syntax, a half-finished edit) is searched as text.
    """
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        if "typing" in source:
            for number, line in enumerate(source.splitlines(), start=1):
                yield from ((match[1] or match[2], number) for match in _ESCAPE_TEXT.finditer(line))
        return
    modules: set[str] = set()
    names: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules |= {alias.asname or alias.name for alias in node.names if alias.name in _TYPING}
        elif isinstance(node, ast.ImportFrom) and node.module in _TYPING:
            names |= {alias.asname or alias.name: alias.name for alias in node.names if alias.name in _ESCAPES}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in names:
            yield names[node.id], node.lineno
        elif (
            isinstance(node, ast.Attribute)
            and node.attr in _ESCAPES
            and isinstance(node.value, ast.Name)
            and node.value.id in modules
        ):
            yield node.attr, node.lineno


def _marks(source: str) -> list[_Mark]:
    marks = [_Mark(Kind.IGNORE, unit, text) for comment, text in _comments(source) for unit in _units(comment)]
    lines = source.splitlines()
    return marks + [_Mark(Kind.CAST, name, lines[number - 1].strip()) for name, number in _escapes(source)]


def _new_marks(before: list[_Mark], after: list[_Mark]) -> list[_Mark]:
    """Return the marks one file gained: for each unit, as many as its count grew by.

    Marks on lines that were already there are kept back, so the ones reported are the new lines.
    """
    grown = Counter((m.kind, m.unit) for m in after) - Counter((m.kind, m.unit) for m in before)
    old = Counter(before)
    changed: list[_Mark] = []
    same: list[_Mark] = []
    for mark in after:
        if old[mark] > 0:
            old[mark] -= 1
            same.append(mark)
        else:
            changed.append(mark)
    new: list[_Mark] = []
    for mark in changed + same:
        if grown[mark.kind, mark.unit] > 0:
            grown[mark.kind, mark.unit] -= 1
            new.append(mark)
    return new


def find(snapshot: Snapshot) -> tuple[Finding, ...]:
    """Return every type check the change switched off, once each."""
    python = sorted(path for path in snapshot.before.keys() | snapshot.after.keys() if is_python(path))
    marks = {path: (_marks(snapshot.before.get(path, "")), _marks(snapshot.after.get(path, ""))) for path in python}
    gone: Counter[_Mark] = Counter()
    for before, after in marks.values():
        gone += Counter(before) - Counter(after)
    findings: dict[Finding, None] = {}
    for path, (before, after) in marks.items():
        own = Counter(before) - Counter(after)
        for mark in _new_marks(before, after):
            if gone[mark] > own[mark]:  # the same line left another file: moved, not new
                gone[mark] -= 1
            else:
                findings[Finding(path, mark.kind, mark.text)] = None
    for path, text in loosened_settings(snapshot.before, snapshot.after):
        findings[Finding(path, Kind.CONFIG, text)] = None
    return tuple(findings)


def _listing(findings: tuple[Finding, ...], reasons: Mapping[str, str]) -> str:
    return "\n".join(f"  {f}" + (f"\n    reason: {reasons[f.key]}" if f.key in reasons else "") for f in findings)


def unexplained(findings: tuple[Finding, ...], reasons: Mapping[str, str]) -> tuple[Finding, ...]:
    """Return the findings that have no reason."""
    return tuple(f for f in findings if f.key not in reasons)


def describe(findings: tuple[Finding, ...]) -> str:
    """Say what was switched off and how to go on: fix the type, or ask the owner."""
    entries = "\n".join(f"  {f.key} <the owner's reason>" for f in findings)
    return (
        "type guard: these changes switch type checks off:\n"
        f"{_listing(findings, {})}\n"
        "Fix the type or restore the setting. If you cannot, stop and ask the user. Only when the user "
        f"agrees to an exception, add its line to {REASONS_PATH} and commit it with the change:\n{entries}"
    )


def on_stop(
    findings: tuple[Finding, ...], *, reported: frozenset[str], reasons: Mapping[str, str]
) -> tuple[Verdict, frozenset[str]]:
    """Block once per finding without a reason; return the verdict and the keys to record.

    A finding that blocked before does not block again, so a stop to ask the user goes through;
    push and CI still catch it.
    """
    new = tuple(f for f in unexplained(findings, reasons) if f.key not in reported)
    if not new:
        return Verdict(allow=True), frozenset()
    return Verdict(allow=False, message=describe(new)), frozenset(f.key for f in new)


def on_push(findings: tuple[Finding, ...], *, reasons: Mapping[str, str]) -> str | None:
    """Return why the user should approve this push, or ``None``; reasons are listed, not hidden."""
    if not findings:
        return None
    return (
        "type guard: this push switches type checks off:\n"
        f"{_listing(findings, reasons)}\n"
        "Approve only if you agreed to these exceptions."
    )
