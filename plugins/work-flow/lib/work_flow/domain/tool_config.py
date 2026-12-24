"""Read mypy and ruff settings from a repository's config files and tell what a change loosened."""

import configparser
import posixpath
import tomllib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

# In each tool's own order of precedence: the first file with settings wins.
MYPY_FILES = ("mypy.ini", ".mypy.ini", "pyproject.toml", "setup.cfg")
RUFF_FILES = (".ruff.toml", "ruff.toml", "pyproject.toml")
CONFIG_FILES = tuple(dict.fromkeys((*MYPY_FILES, *RUFF_FILES)))

type Options = dict[str, object]

_STRICT_FLAGS = frozenset(
    {
        "warn_unused_configs", "disallow_any_generics", "disallow_subclassing_any", "disallow_untyped_calls",
        "disallow_untyped_defs", "disallow_incomplete_defs", "check_untyped_defs", "disallow_untyped_decorators",
        "warn_redundant_casts", "warn_unused_ignores", "warn_return_any", "strict_equality", "strict_bytes",
        "extra_checks", "disallow_implicit_reexport",
    }
)  # fmt: skip
# On without being named: mypy's defaults, with allow_x and implicit_x read as disallow_x off.
_DEFAULT_ON = frozenset(
    {
        "strict_optional", "warn_no_return", "local_partial_types", "disallow_implicit_optional",
        "disallow_redefinition", "disallow_untyped_globals", "disallow_empty_bodies", "report_errors",
        "report_missing_imports",
    }
)  # fmt: skip
_OPPOSITES = {
    "ignore_errors": "report_errors",
    "ignore_missing_imports": "report_missing_imports",
    "implicit_reexport": "disallow_implicit_reexport",
    "no_implicit_reexport": "disallow_implicit_reexport",
    "implicit_optional": "disallow_implicit_optional",
    "no_implicit_optional": "disallow_implicit_optional",
}
_CHECKS = ("disallow_", "warn_", "check_", "strict", "extra_checks", "local_partial_types", "report_")
_RUFF_DEFAULT = frozenset({"E4", "E7", "E9", "F"})
_RUFF_INCLUDE = frozenset({"*.py", "*.pyi"})  # the part of ruff's default that matters here
# Ruff's lists that add to those of an extended file, and the ones a nearer ``select`` starts afresh.
_ADDED = frozenset({"extend-select", "ignore", "extend-ignore", "extend-exclude"})
_RULES = frozenset({"select", "extend-select", "ignore", "extend-ignore"})
# The lint options read here; ruff also accepts them in their old place, outside ``lint``.
_PLUGINS = frozenset({"flake8-annotations", "flake8-errmsg", "flake8-tidy-imports", "mccabe", "pycodestyle", "pylint"})
_LINT = _RULES | _PLUGINS | {"per-file-ignores", "extend-per-file-ignores"}
_TRUE = ("true", "yes", "on", "1")


@dataclass(frozen=True)
class Mypy:
    """mypy's settings: the global ones and those of each module pattern."""

    path: str
    options: Options
    modules: Mapping[str, Options]


@dataclass(frozen=True)
class Ruff:
    """ruff's settings that decide which findings are reported."""

    path: str
    options: Options


def _table(value: object) -> Options:
    return {str(key): item for key, item in value.items()} if isinstance(value, dict) else {}


def _strings(value: object) -> frozenset[str]:
    """Read a list, or a comma or newline separated string, as a set of strings."""
    if isinstance(value, str):
        return frozenset(part.strip() for part in value.replace("\n", ",").split(",") if part.strip())
    return frozenset(str(item) for item in value) if isinstance(value, list) else frozenset()


def _toml(text: str) -> Options:
    """Parse TOML; a file that does not parse holds no settings (the tools themselves then fail)."""
    try:
        return _table(tomllib.loads(text))
    except tomllib.TOMLDecodeError:
        return {}


def _ini(text: str) -> Mapping[str, Options]:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(text)
    except configparser.Error:
        return {}
    return {section: dict(parser[section]) for section in parser.sections()}


def read_mypy(files: Mapping[str, str], folder: str = "") -> Mypy | None:
    """Return the mypy settings that apply in ``folder``, or ``None`` when no file has any."""
    for name in MYPY_FILES:
        path = str(PurePosixPath(folder) / name)
        if path not in files:
            continue
        if name == "pyproject.toml":
            table = _table(_table(_toml(files[path]).get("tool")).get("mypy"))
            overrides = table.pop("overrides", [])
            modules: dict[str, Options] = {}
            for entry in map(_table, overrides if isinstance(overrides, list) else []):
                for module in _strings(entry.pop("module", [])):
                    modules.setdefault(module, {}).update(entry)
        else:
            sections = _ini(files[path])
            table = dict(sections.get("mypy", {}))
            modules = {
                module: dict(options)
                for section, options in sections.items()
                if section.startswith("mypy-")
                for module in _strings(section.removeprefix("mypy-"))
            }
        # mypy reads its own file even when it is empty; the shared ones only with a section for it.
        if table or modules or name in ("mypy.ini", ".mypy.ini"):
            return Mypy(path, table, modules)
    return None


def read_ruff(files: Mapping[str, str], folder: str = "") -> Ruff | None:
    """Return the ruff settings of ``folder`` itself, or ``None`` when no file there has any.

    The files it extends are merged in when ``files`` holds them.
    """
    for name in RUFF_FILES:
        path = str(PurePosixPath(folder) / name)
        options = _ruff_table(files, path)
        if options is not None:
            return Ruff(path, _with_extended(options, files, path))
    return None


def _ruff_table(files: Mapping[str, str], path: str) -> Options | None:
    """Return the ruff settings in one file; ``None`` without the file, or a section for ruff in a shared one."""
    if path not in files:
        return None
    options = _toml(files[path])
    if posixpath.basename(path) == "pyproject.toml":
        options = _table(_table(options.get("tool")).get("ruff"))
        if not options:
            return None
    old_place = {name: options.pop(name) for name in _LINT & options.keys()}
    return options | {"lint": old_place | _table(options.get("lint"))}


def _with_extended(options: Options, files: Mapping[str, str], path: str) -> Options:
    """Merge in the file these settings extend, the one that file extends, and so on."""
    merged, seen = options, {path}
    while isinstance(extended := options.get("extend"), str):
        path = posixpath.normpath(posixpath.join(posixpath.dirname(path), extended))
        parent = None if path in seen else _ruff_table(files, path)
        if parent is None:
            break
        seen.add(path)
        lint, inherited = _table(merged["lint"]), _table(parent["lint"])
        if "select" in lint:
            inherited = {name: value for name, value in inherited.items() if name not in _RULES}
        merged = _merged(merged, parent) | {"lint": _merged(lint, inherited)}
        options = parent
    return merged


def _merged(near: Options, far: Options) -> Options:
    """Merge two tables as ruff does: the nearer value wins, unless ruff adds the two together."""
    both = far | near
    for name in near.keys() & far.keys():
        if name in _ADDED:
            both[name] = sorted(_strings(far[name]) | _strings(near[name]))
        elif name == "extend-per-file-ignores":
            old, new = _table(far[name]), _table(near[name])
            both[name] = {key: sorted(_strings(old.get(key)) | _strings(new.get(key))) for key in old | new}
        elif name in _PLUGINS:
            both[name] = _table(far[name]) | _table(near[name])
    return both


def _ruff_for(files: Mapping[str, str], folder: str) -> Ruff | None:
    """Return the settings ruff uses for files in ``folder``: its own, or the nearest above it."""
    for above in (folder, *map(str, PurePosixPath(folder).parents)):
        found = read_ruff(files, above)
        if found:
            return found
    return None


def _flags(options: Options) -> dict[str, bool]:
    """Read the options that switch a check on or off, each named so that ``True`` is stricter."""
    flags: dict[str, bool] = {}
    for name, value in options.items():
        on = str(value).strip().lower() in _TRUE  # as mypy reads it: 1 is true
        if name in _OPPOSITES:
            flags[_OPPOSITES[name]] = on if name.startswith("no_") else not on
        elif name.startswith("allow_"):
            flags[f"dis{name}"] = not on
        elif name.startswith(_CHECKS):
            flags[name] = on
    return flags


def _is_on(flag: str, flags: Mapping[str, bool]) -> bool:
    if flag in flags:
        return flags[flag]
    return flag in _DEFAULT_ON or (flags.get("strict", False) and flag in _STRICT_FLAGS)


def _switched_off(before: Options, after: Options) -> list[str]:
    old, new = _flags(before), _flags(after)
    off = sorted(flag for flag in old.keys() | new.keys() if _is_on(flag, old) and not _is_on(flag, new))
    # strict going off takes its flags with it: one line says it all.
    return ["strict"] if "strict" in off else off


def _codes_loosened(before: Options, after: Options) -> Iterator[str]:
    for code in sorted(_strings(after.get("disable_error_code")) - _strings(before.get("disable_error_code"))):
        yield f"disable_error_code adds {code}"
    for code in sorted(_strings(before.get("enable_error_code")) - _strings(after.get("enable_error_code"))):
        yield f"enable_error_code drops {code}"


def _within(path: str, targets: frozenset[str]) -> bool:
    return any(str(folder) in targets for folder in (PurePosixPath(path), *PurePosixPath(path).parents))


def only_tightens(settings: str) -> bool:
    """Tell whether an inline ``# mypy:`` comment only switches checks on."""
    options: Options = {}
    for part in settings.split(","):
        name, _, value = part.partition("=")
        options[name.strip().replace("-", "_")] = value.strip() or "true"
    flags = _flags(options)
    return len(flags) == len(options) and all(flags.values())


def _follows(options: Options) -> bool:
    return options.get("follow_imports") in (None, "normal", "error")


def _mypy_loosened(before: Mypy, after: Mypy | None) -> Iterator[str]:
    new = after or Mypy(before.path, {}, {})
    off = _switched_off(before.options, new.options)
    yield from (f"mypy {flag} is off" for flag in off)
    yield from (f"mypy {text}" for text in _codes_loosened(before.options, new.options))
    for pattern in sorted(_strings(new.options.get("exclude")) - _strings(before.options.get("exclude"))):
        yield f"mypy exclude adds {pattern}"
    targets = _strings(new.options.get("files"))
    for path in sorted(_strings(before.options.get("files"))):
        if not _within(path, targets):
            yield f"mypy files drops {path}"
    if _follows(before.options) and not _follows(new.options):
        yield f"mypy follow_imports = {new.options['follow_imports']}"
    for module in sorted(before.modules.keys() | new.modules.keys()):
        old_own, new_own = before.modules.get(module, {}), new.modules.get(module, {})
        old, now = before.options | old_own, new.options | new_own
        # A setting loosened for every module is reported once, above.
        for flag in _switched_off(old, now):
            if flag not in off:
                yield f"mypy override for {module}: {flag} is off"
        yield from (f"mypy override for {module}: {text}" for text in _codes_loosened(old_own, new_own))
        if _follows(old) and not _follows(now) and _follows(new.options):
            yield f"mypy override for {module}: follow_imports = {now['follow_imports']}"


def _lint(options: Options, name: str) -> object:
    return _table(options.get("lint")).get(name)


def _union(options: Options, *names: str) -> frozenset[str]:
    return frozenset[str]().union(*(_strings(_lint(options, name)) for name in names))


def _selected(options: Options) -> frozenset[str]:
    select = _lint(options, "select")
    return (_RUFF_DEFAULT if select is None else _strings(select)) | _union(options, "extend-select")


def _covered(code: str, by: frozenset[str]) -> bool:
    return "ALL" in by or any(code.startswith(prefix) for prefix in by)


def _reported(code: str, selected: frozenset[str]) -> bool:
    """Tell whether ignoring ``code`` hides anything that was selected."""
    return code == "ALL" or _covered(code, selected) or any(rule.startswith(code) for rule in selected)


def _file_ignores(options: Options) -> dict[str, frozenset[str]]:
    merged: dict[str, frozenset[str]] = {}
    for name in ("per-file-ignores", "extend-per-file-ignores"):
        for pattern, codes in _table(_lint(options, name)).items():
            merged[pattern] = merged.get(pattern, frozenset()) | _strings(codes)
    return merged


def _limits(options: Options) -> dict[str, float]:
    """Read the ``max-*`` limits of the lint plugins (complexity, arguments, branches)."""
    limits: dict[str, float] = {}
    for plugin, settings in _table(options.get("lint")).items():
        for name, value in _table(settings).items():
            if name.startswith("max-") and isinstance(value, int | float):
                limits[f"{plugin}.{name}"] = value
    return limits


def _ruff_loosened(before: Ruff, after: Ruff | None) -> Iterator[str]:
    old = before.options
    new = after.options if after else {}
    selected, ignored = _selected(old), _union(old, "ignore", "extend-ignore")
    for code in sorted(selected):
        if not _covered(code, _selected(new)):
            yield f"ruff select drops {code}"
    for code in sorted(_union(new, "ignore", "extend-ignore")):
        if not _covered(code, ignored) and _reported(code, selected):
            yield f"ruff ignore adds {code}"
    old_files = _file_ignores(old)
    for pattern, codes in sorted(_file_ignores(new).items()):
        for code in sorted(codes):
            known = _covered(code, ignored | old_files.get(pattern, frozenset()))
            if not known and _reported(code, selected):
                yield f"ruff per-file-ignores for {pattern} adds {code}"
    yield from _files_dropped(old, new)
    tidy = [_table(_table(_lint(o, "flake8-tidy-imports")).get("banned-api")) for o in (old, new)]
    yield from (f"ruff banned-api drops {name}" for name in sorted(tidy[0].keys() - tidy[1].keys()))
    if _allows_star_any(new) and not _allows_star_any(old):
        yield "ruff allow-star-arg-any is on"
    limits = _limits(new)
    for name, value in sorted(_limits(old).items()):
        if limits.get(name, value) > value:
            yield f"ruff {name} raised from {value} to {limits[name]}"


def _files_dropped(old: Options, new: Options) -> Iterator[str]:
    for pattern in sorted(_excluded(new) - _excluded(old)):
        if not pattern.startswith(".claude"):  # Claude Code's own folder, not the project's code
            yield f"ruff exclude adds {pattern}"
    for pattern in sorted(_included(old) - _included(new)):
        yield f"ruff include drops {pattern}"


def _excluded(options: Options) -> frozenset[str]:
    """Read the excludes of ruff itself and of its linter; both apply."""
    lint = _table(options.get("lint"))
    return _strings(options.get("exclude")) | _strings(options.get("extend-exclude")) | _strings(lint.get("exclude"))


def _included(options: Options) -> frozenset[str]:
    include = options.get("include")
    return _RUFF_INCLUDE if include is None else _strings(include)


def _allows_star_any(options: Options) -> bool:
    return _table(_lint(options, "flake8-annotations")).get("allow-star-arg-any") is True


def loosened_settings(before: Mapping[str, str], after: Mapping[str, str]) -> Iterator[tuple[str, str]]:
    """Yield (config file, what was loosened) for every folder with mypy or ruff settings.

    Both mappings hold every config file of a folder in which one of them changed, and of the
    folders above it: a new ruff file replaces the settings ruff found there before. A tool that
    had no settings before has nothing to loosen.
    """
    paths = before.keys() | after.keys()
    folders = {str(PurePosixPath(p).parent) for p in paths if PurePosixPath(p).name in CONFIG_FILES}
    for folder in sorted(folders):
        mypy = read_mypy(before, folder)
        own = read_ruff(before, folder) or read_ruff(after, folder)
        ruff = _ruff_for(before, folder) if own else None
        if mypy is not None:
            now = read_mypy(after, folder)
            yield from ((now.path if now else mypy.path, text) for text in _mypy_loosened(mypy, now))
        if ruff is not None:
            current = _ruff_for(after, folder)
            yield from ((current.path if current else ruff.path, text) for text in _ruff_loosened(ruff, current))
