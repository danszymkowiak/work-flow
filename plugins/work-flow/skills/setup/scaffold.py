"""Set up a Python repository from the work-flow templates.

Usage:
  python scaffold.py files DEST --project NAME --description TEXT [--package NAME]
                          [--author NAME] [--email ADDRESS] [--python 3.14]
                          [--ci github|bitbucket|none] [--no-license] [--marketplace URL]
  python scaffold.py backlog-dod DEST
  python scaffold.py runtime DEST

``files`` copies ``templates/`` and the chosen ``ci/<host>/`` into DEST, filling in the
placeholders, and copies the work-flow runtime into ``.claude/work-flow/lib`` with its stamp
(``STAMP``, rewritten whenever the runtime is copied), which the plugin's session-start hook
compares with its own runtime. Other existing files are never overwritten; they are listed as
skipped, after the files written, those that differ from their template last, each with the template's path. Only the
template's own text is compared: the values filled in (names, versions, dates) may be anything, since
a rerun cannot know what an earlier run was given. A path Claude Code's sandbox covers with a
placeholder (a character device, expected to be /dev/null) is listed as blocked, to be written
outside the sandbox.
``runtime`` replaces DEST's ``.claude/work-flow/lib/work_flow`` with the plugin's runtime and
rewrites its stamp, and changes nothing else: the refresh after a plugin update. The copy is made
and stamped in a temp folder, then swapped in, so a failure leaves the old copy and stamp in place.
``backlog-dod`` adds the Definition of Done
to ``backlog/config.yml`` after ``backlog init``. Needs only the standard library (Python 3.13+).
"""

import argparse
import datetime
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates"
CI = HERE / "ci"
# <plugin>/skills/setup in a plugin install; <repo>/.claude/skills/setup in a plain copy
# (`work-flow sync`), whose runtime is in <repo>/.claude/work-flow/lib.
_LIB = HERE.parent.parent / "lib"
RUNTIME = (_LIB if _LIB.is_dir() else HERE.parent.parent / "work-flow" / "lib") / "work_flow"
RUNTIME_DIR = Path(".claude", "work-flow", "lib")
# Stored under other names so git and tools do not apply them to the skill's own folder.
RENAMES = {
    "gitignore": ".gitignore",
    "semgrepignore": ".semgrepignore",
    "pyproject.toml.tmpl": "pyproject.toml",
}
LICENSE_MARK = "  # work-flow: license"
MARKETPLACE = "__MARKETPLACE__"  # filled in through the JSON of SETTINGS, not as text
SETTINGS = ".claude/settings.json"
DEFINITION_OF_DONE = [
    "make check passes",
    "Every acceptance criterion is checked by a named test or command, and passes",
    "No existing test was edited or deleted to make the change pass",
    "New dependencies and import-contract changes reference a decision record",
]


def _output(*command: str) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def uv_build_requirement() -> str:
    """Pin uv_build to the installed uv's minor version, as `uv init` does."""
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", _output("uv", "--version"))
    if not match:
        return "uv_build"
    major, minor, patch = (int(g) for g in match.groups())
    return f"uv_build>={major}.{minor}.{patch},<{major}.{minor + 1}.0"


def _sources(ci: str, *, no_license: bool) -> list[tuple[Path, Path]]:
    roots = [TEMPLATES] + ([CI / ci] if ci != "none" else [])
    return [
        (root, source)
        for root in roots
        for source in sorted(root.rglob("*"))
        if source.is_file()
        and "__pycache__" not in source.parts
        and not (no_license and source.name.startswith("LICENSE"))
    ]


def _is_sandbox_placeholder(path: Path) -> bool:
    """Claude Code's sandbox binds a character device (expected: /dev/null) over some files."""
    return stat.S_ISCHR(path.stat().st_mode)


def _settings(text: str, marketplace: str | None) -> str:
    settings = json.loads(text)
    if marketplace:
        settings["extraKnownMarketplaces"]["work-flow"]["source"]["url"] = marketplace
    else:
        settings.pop("extraKnownMarketplaces", None)
    return json.dumps(settings, indent=2) + "\n"


def _licensed(text: str, *, no_license: bool) -> str:
    """Drop the lines marked as belonging to the license, or only their mark."""
    if no_license:
        return "".join(line for line in text.splitlines(keepends=True) if LICENSE_MARK not in line)
    return text.replace(LICENSE_MARK, "")


def _difference(existing: Path, source: Path, placeholders: list[str], *, no_license: bool) -> str:
    """Return the remark for a skipped file: ``""`` if it says what the template says.

    Any text on one line counts as a filled-in placeholder, and line endings are ignored.
    """
    template = _licensed(source.read_text(encoding="utf-8"), no_license=no_license)
    forms = [template]
    if source == TEMPLATES / SETTINGS:  # with or without a marketplace, whatever this run was given
        forms = [_settings(template, None), _settings(template, MARKETPLACE)]
    try:
        text = existing.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return f" (not compared with its template: {error.strerror})"
    for form in forms:
        pattern = re.escape(form)
        for placeholder in (*placeholders, MARKETPLACE):
            pattern = pattern.replace(placeholder, r"[^\n]*")
        if re.fullmatch(pattern, text):
            return ""
    return f" (differs from its template {source})"


def _files(args: argparse.Namespace) -> int:
    for name in ("project", "description", "author", "email"):
        if any(c in getattr(args, name) for c in '"\\\n'):
            print(f"error: --{name} may not contain double quotes, backslashes or newlines")
            return 2
    package = args.package or args.project.replace("-", "_")
    if not package.isidentifier():
        print(f"error: package name {package!r} is not a Python identifier")
        return 2
    values = {
        "__PROJECT__": args.project,
        "__PACKAGE__": package,
        "__DESCRIPTION__": args.description.rstrip("."),
        "__AUTHOR__": args.author,
        "__EMAIL__": args.email,
        "__DATE__": datetime.date.today().isoformat(),
        "__UV_BUILD__": uv_build_requirement(),
        "__PYTHON__": args.python,
    }

    def fill(text: str) -> str:
        for key, value in values.items():
            text = text.replace(key, value)
        return _licensed(text, no_license=args.no_license)

    written, blocked = [], []
    skipped: dict[Path, str] = {}  # each with its remark
    for root, source in _sources(args.ci, no_license=args.no_license):
        relative = Path(*(RENAMES.get(p, fill(p)) for p in source.relative_to(root).parts))
        target = args.dest / relative
        if target.exists():
            if _is_sandbox_placeholder(target):
                blocked.append(relative)
                continue
            skipped[relative] = _difference(target, source, list(values), no_license=args.no_license)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.name.startswith("LICENSE"):
            shutil.copyfile(source, target)
        else:
            text = fill(source.read_text(encoding="utf-8"))
            if relative.as_posix() == SETTINGS:
                text = _settings(text, args.marketplace)
            target.write_bytes(text.encode("utf-8"))  # LF on every platform
            shutil.copymode(source, target)
        written.append(relative)
    runtime = args.dest / RUNTIME_DIR / "work_flow"
    if runtime.exists():
        skipped[runtime.relative_to(args.dest)] = ""  # its STAMP says whether it is current
    else:
        try:
            written += [path.relative_to(args.dest) for path in _copy_runtime(args.dest)]
        except (OSError, ImportError) as error:
            _report(args.dest, written, skipped, blocked)
            # Exit 1: the hooks need the runtime, so setup must not carry on as if it were done.
            print(f"error: runtime not installed: {error}; fix the cause and run files again (it skips what exists)")
            return 1
    _report(args.dest, written, skipped, blocked)
    return 0


def _copy_runtime(dest: Path) -> tuple[Path, Path]:
    """Install the plugin's runtime in ``dest`` with its stamp; return both paths.

    The copy goes to a sibling temp folder and is stamped there, then swapped in: a failure
    at any point leaves the old copy and STAMP (or no copy, if there was none) in place, or,
    if even putting it back fails, the old copy in ``.work_flow.old`` for the next run to restore
    (on a first install, an unstamped ``work_flow`` for the next run to replace).
    """
    if not RUNTIME.is_dir():
        raise FileNotFoundError(f"the plugin's runtime {RUNTIME} not found")
    sys.path.insert(0, str(RUNTIME.parent))  # one definition of the stamp, shared with the hook
    from work_flow.domain.runtime_stamp import STAMP_PATH, runtime_stamp  # noqa: PLC0415
    from work_flow.io.filesystem import LocalFilesystem  # noqa: PLC0415

    def stamp_of(root: Path) -> str:
        return runtime_stamp(LocalFilesystem().read_tree(str(root), "work_flow"))

    lib, stamp = dest / RUNTIME_DIR, dest / STAMP_PATH
    staging = lib / ".work_flow.new"
    lib.mkdir(parents=True, exist_ok=True)
    _clear_leftovers(lib, stamp, stamp_of)
    try:
        shutil.copytree(RUNTIME, staging / "work_flow", ignore=shutil.ignore_patterns("__pycache__"))
        (staging / "STAMP").write_bytes(f"{stamp_of(staging)}\n".encode())
        _swap_in(lib, staging, stamp)
    finally:
        _remove(staging)
    return lib / "work_flow", stamp


def _clear_leftovers(lib: Path, stamp: Path, stamp_of: Callable[[Path], str]) -> None:
    """Finish what a run killed partway left: keep whichever copy STAMP (written last) names."""
    target, old = lib / "work_flow", lib / ".work_flow.old"
    _remove(lib / ".work_flow.new")
    if old.exists():
        committed = target.exists() and stamp.is_file() and stamp.read_text().strip() == stamp_of(lib)
        if committed:  # the old copy is no longer needed: set it aside for the sweep below to delete
            try:
                _set_aside(lib, old.name)  # a rename, so a copy that cannot be deleted no longer blocks the swap
            except OSError:
                _remove(old)  # if this fails too, the swap's first rename fails and leaves everything as it was
        else:
            try:
                _put_back(lib)
            except OSError as error:
                raise _PutBackError(f"an earlier run's old copy could not be put back: {error}") from error
    for failed in sorted(lib.iterdir()):
        if failed.is_dir() and _SET_ASIDE.fullmatch(failed.name):
            _remove(failed)


def _swap_in(lib: Path, staging: Path, stamp: Path) -> None:
    """Replace ``lib/work_flow`` and the stamp with the staged ones, putting the old back on failure."""
    target, old = lib / "work_flow", lib / ".work_flow.old"
    had_old = target.exists()
    if had_old:
        target.rename(old)
    try:
        (staging / "work_flow").rename(target)
        os.replace(staging / "STAMP", stamp)  # the last step: STAMP is old or new, never partial
    except BaseException as failure:
        try:
            failed = _put_back(lib) if had_old else _set_aside(lib)
        except OSError as undo:
            if not isinstance(failure, Exception):
                raise failure from undo  # an interrupt stays one; the next run finishes the rollback
            kind = _PutBackError if had_old else _UnstampedError
            raise kind(f"{failure}; undoing it failed too: {undo}") from failure
        if failed:
            _remove(failed)
        raise
    _remove(old)


class _PutBackError(OSError):
    """Putting the old copy back failed; it is still in ``.work_flow.old``."""


class _UnstampedError(OSError):
    """A first install failed and its copy could not be moved away; ``work_flow`` has no STAMP."""


_SET_ASIDE = re.compile(r"\.work_flow\.failed(\.\d+)?")


def _put_back(lib: Path) -> Path | None:
    """Set ``work_flow`` (if any) aside and move ``.work_flow.old`` back; return where it was set aside.

    Nothing is deleted here, so the old copy survives a failure at any step.
    """
    failed = _set_aside(lib)
    (lib / ".work_flow.old").rename(lib / "work_flow")
    return failed


def _set_aside(lib: Path, name: str = "work_flow") -> Path | None:
    """Rename ``lib/name`` (if any) to a ``.work_flow.failed*`` name not yet taken; return it.

    Earlier ``.work_flow.failed*`` folders that could not be deleted stay where they are: a rename
    onto an existing folder fails on Windows (and on POSIX when it is not empty).
    """
    target = lib / name
    if not target.exists():
        return None
    failed, n = lib / ".work_flow.failed", 0
    while failed.exists():
        n += 1
        failed = lib / f".work_flow.failed.{n}"
    target.rename(failed)
    return failed


def _remove(folder: Path) -> None:
    """Delete ``folder`` if present, clearing read-only bits; name it if it cannot be deleted."""

    def writable_and_retry(func: Callable[[str], object], path: str, _error: BaseException) -> None:
        for each in (Path(path).parent, Path(path)):
            each.chmod(each.lstat().st_mode | stat.S_IRWXU)
        func(path)

    if not folder.exists():
        return
    try:
        shutil.rmtree(folder, onexc=writable_and_retry)
    except OSError as error:
        print(f"note: could not delete {folder} ({error}); delete it by hand")


def _runtime(dest: Path) -> int:
    lib = dest / RUNTIME_DIR
    if not lib.is_dir():
        print(f"error: {lib} not found; run scaffold.py files first")
        return 1
    if (lib / "work_flow").resolve() == RUNTIME.resolve():
        print(f"{lib} is already the runtime this script runs from; left unchanged")
        return 0
    try:
        paths = _copy_runtime(dest)
    except (OSError, ImportError) as error:
        print(f"error: {error}")
        print(_after_failure(lib, error))
        return 1
    for path in paths:
        print(f"wrote {path.relative_to(dest).as_posix()}")
    return 0


def _after_failure(lib: Path, error: BaseException) -> str:
    if isinstance(error, _PutBackError):
        old = lib / ".work_flow.old"
        return f"the old copy could not be put back; it is in {old}; run this command again to restore it"
    if isinstance(error, _UnstampedError):
        return f"{lib / 'work_flow'} is the new copy, unstamped; run this command again to replace it"
    return f"{lib / 'work_flow'} and STAMP were left as they were"


def _report(dest: Path, written: list[Path], skipped: dict[Path, str], blocked: list[Path]) -> None:
    print(f"Wrote {len(written)} files to {dest}")
    for path in written:
        print(f"  wrote: {path.as_posix()}")
    for path, remark in sorted(skipped.items(), key=lambda item: bool(item[1])):  # stable: remarks last
        print(f"  skipped (exists): {path.as_posix()}{remark}")
    for path in blocked:
        print(f"  blocked by the sandbox: {path.as_posix()} (write it outside the sandbox)")


def _backlog_dod(dest: Path) -> int:
    config = dest / "backlog" / "config.yml"
    if not config.is_file():
        print(f"error: {config} not found; run backlog init first")
        return 1
    text = config.read_text(encoding="utf-8")
    if re.search(r"^definition_of_done:", text, re.MULTILINE):
        print("definition_of_done is already set; left unchanged")
        return 0
    line = f"definition_of_done: {json.dumps(DEFINITION_OF_DONE)}\n"
    config.write_bytes((text.rstrip("\n") + "\n" + line).encode("utf-8"))
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    files = commands.add_parser("files", help="copy the templates into DEST")
    files.add_argument("dest", type=Path)
    files.add_argument("--project", required=True, help="distribution and CLI name, e.g. my-tool")
    files.add_argument("--description", required=True, help="one line")
    files.add_argument("--package", help="import name; defaults to project with - as _")
    files.add_argument("--author", default=None)
    files.add_argument("--email", default=None)
    files.add_argument("--python", default="3.14", help="Python version (default 3.14)")
    files.add_argument("--ci", choices=["github", "bitbucket", "none"], default="github")
    files.add_argument("--no-license", action="store_true", help="no LICENSE files")
    files.add_argument("--marketplace", help="git URL of the work-flow marketplace")
    dod = commands.add_parser("backlog-dod", help="add the Definition of Done to backlog")
    dod.add_argument("dest", type=Path)
    refresh = commands.add_parser("runtime", help="replace DEST's vendored runtime and stamp")
    refresh.add_argument("dest", type=Path)
    args = parser.parse_args(argv)
    if args.command == "backlog-dod":
        return _backlog_dod(args.dest)
    if args.command == "runtime":
        return _runtime(args.dest)
    args.author = args.author or _output("git", "config", "user.name")
    args.email = args.email or _output("git", "config", "user.email")
    return _files(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
