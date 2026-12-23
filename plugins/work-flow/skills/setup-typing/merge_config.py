"""Merge the python-standards settings into a repository's own config files.

  uv run --no-project --with tomlkit --with ruamel.yaml python merge_config.py DEST          # show the diff
  uv run --no-project --with tomlkit --with ruamel.yaml python merge_config.py DEST --apply  # write it

Adds what is missing to ``pyproject.toml`` and ``.pre-commit-config.yaml``, keeping comments and
order, and copies the semgrep rules and the type guard script when they are absent. A setting that
is there with another value is never changed: it is listed as a conflict for the user to decide.
"""

import argparse
import difflib
import re
import sys
import tomllib
from collections.abc import Iterable, MutableMapping
from dataclasses import dataclass, field
from pathlib import Path

import tomlkit
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError
from tomlkit.items import Array, Item
from tomlkit.items import Table as TomlTable

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "setup" / "templates"
PYPROJECT = "pyproject.toml"
PRE_COMMIT = ".pre-commit-config.yaml"
# Target path: source in the templates. The rules' own fixtures stay out: they break the rules.
COPIED = {
    "semgrep/python-standards.yml": "semgrep/python-standards.yml",
    "scripts/type_guard.py": "scripts/type_guard.py",
    ".semgrepignore": "semgrepignore",  # semgrep's built-in list skips tests/
}
RUFF_CODES = ("ANN401", "PGH003", "TID251", "TC002", "TC004", "TC005")
BANNED = ("typing.cast", "typing_extensions.cast")
BANNED_MESSAGE = "Fix the type, or narrow it with isinstance."
RUNTIME_BASES = (
    "pydantic.BaseModel",
    "pydantic_settings.BaseSettings",
    "pandera.polars.DataFrameModel",
    "pandera.pandas.DataFrameModel",
)
SEMGREP = "semgrep --quiet --error --metrics=off --disable-version-check --config semgrep/python-standards.yml"

type Table = MutableMapping[str, object]


@dataclass
class _Plan:
    """The new text of each file, and what a person has to decide."""

    files: dict[str, str] = field(default_factory=dict)
    conflicts: list[str] = field(default_factory=list)


def _table(parent: Table, *names: str) -> Table:
    """Return a nested table, adding the ones that are missing."""
    for name in names:
        if name not in parent:
            parent[name] = tomlkit.table()
        child = parent[name]
        if not isinstance(child, MutableMapping):
            raise TypeError(f"{PYPROJECT}: {name} is not a table")
        parent = child
    return parent


def _set(table: Table, where: str, name: str, value: object, plan: _Plan) -> None:
    if name not in table:
        table[name] = value
    elif table[name] != value:
        plan.conflicts.append(f"{where}.{name} is {table[name]!r}; the standard is {value!r}")


def _add(table: Table, where: str, name: str, values: Iterable[str], plan: _Plan) -> None:
    """Add the values a list lacks, creating it if needed."""
    current = table.get(name)
    if current is None:
        table[name] = list(values)
    elif isinstance(current, Array):
        for value in values:
            if value not in current:
                current.append(value)
    else:
        plan.conflicts.append(f"{where}.{name} is {current!r}, not a list; add {', '.join(values)} by hand")


def _elsewhere(dest: Path, names: tuple[str, ...], marker: str) -> str | None:
    """Return the file that holds a tool's settings in place of ``pyproject.toml``, if any."""
    for name in names:
        path = dest / name
        if path.is_file() and marker in path.read_text(encoding="utf-8"):
            return name
    return None


def _depends_on_pydantic(document: Table) -> bool:
    """Look in the dependencies only: ruff's settings name pydantic without needing it."""
    project = document.get("project")
    declared = [document.get("dependency-groups")]
    if isinstance(project, MutableMapping):
        declared += [project.get("dependencies"), project.get("optional-dependencies")]
    return bool(re.search(r"[\"']pydantic\b", repr([_plain(part) for part in declared])))


def _plain(value: object) -> object:
    return value.unwrap() if isinstance(value, Item) else value


def _keeps(before: object, after: object) -> bool:
    """Tell whether everything in ``before`` is in ``after``, at the same place and in the same order."""
    if isinstance(before, dict):
        return isinstance(after, dict) and all(k in after and _keeps(v, after[k]) for k, v in before.items())
    if isinstance(before, list):
        return isinstance(after, list) and after[: len(before)] == before
    return before == after


def _merge_pyproject(text: str, dest: Path, plan: _Plan) -> str:
    """Return the merged file, or ``text`` itself when merging it would lose or misplace anything.

    tomlkit misplaces tables next to dotted keys and drops a comma before a trailing comment, so
    the result is read back with ``tomllib`` and compared with the original.
    """
    trial = _Plan()
    try:
        document = tomlkit.parse(text)
        _merge_mypy(document, dest, trial)
        _merge_ruff(document, dest, trial)
        merged = tomlkit.dumps(document)
        read_back = tomllib.loads(merged)
        sound = _keeps(tomllib.loads(text), read_back) and read_back == document.unwrap()
    except (KeyError, TypeError, ValueError):  # tomlkit's and tomllib's parse errors are ValueErrors
        sound = False
    if not sound:
        plan.conflicts.append(
            f"{PYPROJECT} is written in a way this script cannot extend safely (dotted keys, inline tables or a"
            f" comment ending a list); add the settings by hand from {TEMPLATES / 'pyproject.toml.tmpl'}"
        )
        return text
    plan.conflicts += trial.conflicts
    return merged


def _oldest_python(document: Table) -> tuple[int, int] | None:
    project = document.get("project")
    required = project.get("requires-python") if isinstance(project, MutableMapping) else None
    match = re.search(r">=\s*(\d+)\.(\d+)", str(required))
    return (int(match[1]), int(match[2])) if match else None


def _merge_mypy(document: Table, dest: Path, plan: _Plan) -> None:
    other = _elsewhere(dest, ("mypy.ini", ".mypy.ini"), "[mypy")
    if other is None and "mypy" not in _table(document, "tool"):
        other = _elsewhere(dest, ("setup.cfg",), "[mypy")
    if other:
        plan.conflicts.append(
            f"mypy reads {other}; add there by hand: strict, disallow_any_explicit,"
            " enable_error_code = ignore-without-code"
        )
        return
    mypy = _table(document, "tool", "mypy")
    _set(mypy, "tool.mypy", "strict", True, plan)
    _set(mypy, "tool.mypy", "disallow_any_explicit", True, plan)
    _add(mypy, "tool.mypy", "enable_error_code", ["ignore-without-code"], plan)
    if _depends_on_pydantic(document):
        _add(mypy, "tool.mypy", "plugins", ["pydantic.mypy"], plan)


def _merge_ruff(document: Table, dest: Path, plan: _Plan) -> None:
    other = _elsewhere(dest, (".ruff.toml", "ruff.toml"), "")
    if other:
        plan.conflicts.append(f"ruff reads {other}; add there by hand: {', '.join(RUFF_CODES)} and the typing.cast ban")
        return
    ruff = _table(document, "tool", "ruff")
    # .claude holds the vendored work-flow runtime; pre-commit passes file names, so force it.
    _add(ruff, "tool.ruff", "extend-exclude", [".claude"], plan)
    _set(ruff, "tool.ruff", "force-exclude", True, plan)
    lint = _table(ruff, "lint")
    # ruff still reads a select placed outside lint, but not once lint has its own.
    home, where = (ruff, "tool.ruff") if "select" in ruff else (lint, "tool.ruff.lint")
    selected = home.get("select")
    missing = [
        code
        for code in RUFF_CODES
        if not (isinstance(selected, Array) and any(s == "ALL" or code.startswith(str(s)) for s in selected))
    ]
    if missing:
        _add(home, where, "select" if selected is not None else "extend-select", missing, plan)
    for name in ("ignore", "extend-ignore"):
        ignored = home.get(name)
        for code in RUFF_CODES:
            if isinstance(ignored, Array) and any(code.startswith(str(i)) for i in ignored):
                plan.conflicts.append(f"{where}.{name} switches {code} off")
    banned = _table(lint, "flake8-tidy-imports", "banned-api")
    for name in BANNED:
        if name not in banned:
            entry = tomlkit.inline_table()
            entry["msg"] = BANNED_MESSAGE
            banned[name] = entry
    is_new = "flake8-type-checking" not in lint
    checking = _table(lint, "flake8-type-checking")
    _add(checking, "tool.ruff.lint.flake8-type-checking", "runtime-evaluated-base-classes", RUNTIME_BASES, plan)
    if is_new and isinstance(checking, TomlTable):
        checking.add(tomlkit.nl())  # a blank line before the next table
    oldest = _oldest_python(document)
    if oldest and oldest < (3, 14):
        # Annotations are evaluated before 3.14, so without this the TC rules find nothing.
        _set(lint, "tool.ruff.lint", "future-annotations", True, plan)


def _hook(hook_id: str, name: str, entry: str, *extra: str) -> list[str]:
    return [
        f"- id: {hook_id}",
        f"  name: {name}",
        f"  entry: {entry}",
        "  language: system",
        "  types_or: [python, pyi]",
        *extra,
    ]


def _merge_pre_commit(text: str, plan: _Plan) -> str:
    """Add the missing hooks as one more ``local`` repo at the end of the list.

    Inserted as text, in the list's own indentation, so nothing already in the file is restyled.
    """
    yaml = YAML(typ="safe")
    before = yaml.load(text)
    hooks = [hook for repo in before["repos"] for hook in repo["hooks"]]
    wanted: list[str] = []
    if not any(hook["id"] in ("ruff", "ruff-check") for hook in hooks):
        wanted += _hook("ruff-check", "ruff check", "uv run ruff check")
    if not any("python-standards.yml" in str(hook.get("entry", "")) for hook in hooks):
        exclude = r"  exclude: ^(semgrep|\.claude)/"
        wanted += _hook("python-standards", "semgrep (python-standards)", f"uv run {SEMGREP}", exclude)
    if not wanted:
        return text
    lines = text.splitlines(keepends=True)
    start = next((n for n, line in enumerate(lines) if re.match(r"repos:\s*(#.*)?$", line)), None)
    if start is None:
        plan.conflicts.append(f"{PRE_COMMIT}: repos is not a block list; add these hooks by hand: {' '.join(wanted)}")
        return text
    # The list ends at the next top-level key; an unindented "- repo" still belongs to it.
    end = next((n for n in range(start + 1, len(lines)) if re.match(r"[A-Za-z_]", lines[n])), len(lines))
    indent = next((m[1] for line in lines[start + 1 : end] if (m := re.match(r"( *)- ", line))), "  ")
    block = [f"{indent}- repo: local", f"{indent}  hooks:", *(f"{indent}    {line}" for line in wanted)]
    if end and not lines[end - 1].endswith("\n"):
        lines[end - 1] += "\n"
    merged = "".join([*lines[:end], *(f"{line}\n" for line in block), *lines[end:]])
    after = yaml.load(merged)
    if after["repos"][:-1] != before["repos"]:
        raise ValueError(f"{PRE_COMMIT}: the merged file does not read back as expected")
    return merged


def plan_merge(dest: Path) -> _Plan:
    """Work out every change without writing anything."""
    plan = _Plan()
    plan.files[PYPROJECT] = _merge_pyproject(_read(dest / PYPROJECT)[0], dest, plan)
    if (dest / PRE_COMMIT).is_file():
        text = _read(dest / PRE_COMMIT)[0]
        try:
            plan.files[PRE_COMMIT] = _merge_pre_commit(text, plan)
        except (KeyError, TypeError, ValueError, YAMLError) as error:
            plan.conflicts.append(f"{PRE_COMMIT} could not be merged ({error}); left unchanged")
    for name, template in COPIED.items():
        source = _read(TEMPLATES / template)[0]
        if not (dest / name).exists():
            plan.files[name] = source
        elif _read(dest / name)[0] != source:
            plan.conflicts.append(f"{name} exists and differs from the plugin's; left unchanged")
    return plan


def _read(path: Path) -> tuple[str, str]:
    """Return a file's text with plain newlines, and the newline it uses; ``""`` when it is missing."""
    text = path.read_bytes().decode("utf-8") if path.exists() else ""
    newline = "\r\n" if "\r\n" in text else "\n"
    return text.replace("\r\n", "\n"), newline


def _diff(dest: Path, name: str, new: str) -> str:
    path = dest / name
    if not path.exists():
        return f"new file: {name} ({len(new.splitlines())} lines)\n"
    lines = difflib.unified_diff(
        _read(path)[0].splitlines(keepends=True), new.splitlines(keepends=True), f"a/{name}", f"b/{name}"
    )
    return "".join(line if line.endswith("\n") else f"{line}\n" for line in lines)


def main(argv: list[str]) -> int:
    """Show the merge, or write it with ``--apply``."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("dest", type=Path)
    parser.add_argument("--apply", action="store_true", help="write the changes; without it they are only shown")
    args = parser.parse_args(argv)
    if not (args.dest / PYPROJECT).is_file():
        print(f"error: {args.dest / PYPROJECT} not found")
        return 2
    plan = plan_merge(args.dest)
    changed = {name: text for name, text in plan.files.items() if _read(args.dest / name)[0] != text}
    for name, text in changed.items():
        print(_diff(args.dest, name, text), end="")
        if args.apply:
            target = args.dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.replace("\n", _read(target)[1]).encode("utf-8"))
    for conflict in plan.conflicts:
        print(f"conflict, not changed: {conflict}")
    if not changed:
        print("nothing to add")
    elif not args.apply:
        print("nothing written; run again with --apply")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
