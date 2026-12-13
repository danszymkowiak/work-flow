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
skipped. A path Claude Code's sandbox covers with a placeholder (a character device, expected
to be /dev/null) is listed as blocked, to be written outside the sandbox.
``runtime`` replaces DEST's ``.claude/work-flow/lib/work_flow`` with the plugin's runtime and
rewrites its stamp, and changes nothing else: the refresh after a plugin update.
``backlog-dod`` adds the Definition of Done
to ``backlog/config.yml`` after ``backlog init``. Needs only the standard library (Python 3.13+).
"""

import argparse
import datetime
import json
import re
import shutil
import stat
import subprocess
import sys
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


def _sources(ci: str) -> list[tuple[Path, Path]]:
    roots = [TEMPLATES] + ([CI / ci] if ci != "none" else [])
    return [
        (root, source)
        for root in roots
        for source in sorted(root.rglob("*"))
        if source.is_file() and "__pycache__" not in source.parts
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
        if LICENSE_MARK not in text:
            return text
        lines = text.splitlines(keepends=True)
        if args.no_license:
            return "".join(line for line in lines if LICENSE_MARK not in line)
        return text.replace(LICENSE_MARK, "")

    written, skipped, blocked = [], [], []
    for root, source in _sources(args.ci):
        relative = Path(*(RENAMES.get(p, fill(p)) for p in source.relative_to(root).parts))
        if args.no_license and source.name.startswith("LICENSE"):
            continue
        target = args.dest / relative
        if target.exists():
            (blocked if _is_sandbox_placeholder(target) else skipped).append(relative)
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
        skipped.append(runtime.relative_to(args.dest))
    else:
        written += [path.relative_to(args.dest) for path in _copy_runtime(args.dest)]
    _report(args.dest, written, skipped, blocked)
    return 0


def _copy_runtime(dest: Path) -> tuple[Path, Path]:
    """Copy the plugin's runtime into ``dest`` and write its stamp; return both paths."""
    sys.path.insert(0, str(RUNTIME.parent))  # one definition of the stamp, shared with the hook
    from work_flow.domain.runtime_stamp import STAMP_PATH, runtime_stamp  # noqa: PLC0415
    from work_flow.io.filesystem import LocalFilesystem  # noqa: PLC0415

    lib = dest / RUNTIME_DIR
    shutil.copytree(RUNTIME, lib / "work_flow", ignore=shutil.ignore_patterns("__pycache__"))
    stamp = runtime_stamp(LocalFilesystem().read_tree(str(lib), "work_flow"))
    (dest / STAMP_PATH).write_bytes(f"{stamp}\n".encode())
    return lib / "work_flow", dest / STAMP_PATH


def _runtime(dest: Path) -> int:
    lib = dest / RUNTIME_DIR
    if not lib.is_dir():
        print(f"error: {lib} not found; run scaffold.py files first")
        return 1
    if (lib / "work_flow").resolve() == RUNTIME.resolve():
        print(f"{lib} is already the runtime this script runs from; left unchanged")
        return 0
    if (lib / "work_flow").exists():
        shutil.rmtree(lib / "work_flow")
    for path in _copy_runtime(dest):
        print(f"wrote {path.relative_to(dest).as_posix()}")
    return 0


def _report(dest: Path, written: list[Path], skipped: list[Path], blocked: list[Path]) -> None:
    print(f"Wrote {len(written)} files to {dest}")
    for path in skipped:
        print(f"  skipped (exists): {path.as_posix()}")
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
