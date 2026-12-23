"""Fail if a branch switches type checks off without the owner's reason.

Usage: python scripts/type_guard.py --base origin/main [--root DIR]

The check lives in the work-flow package. This script finds it, in this order: the
folder in WORK_FLOW_LIB, the copy in .claude/work-flow/lib, or an installed work_flow.
A repository without a remote has no base yet, so outside CI (the ``CI`` variable) it
passes with a note.
Exit codes: 0 clean, 1 problems found, 2 work-flow not found or base not readable.
"""

import importlib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _find_lib() -> bool:
    vendored = REPO / ".claude" / "work-flow" / "lib"
    for lib in (os.environ.get("WORK_FLOW_LIB"), vendored):
        if lib and (Path(lib) / "work_flow").is_dir():
            sys.path.insert(0, str(lib))
            return True
    return importlib.util.find_spec("work_flow") is not None


def _has_remote() -> bool:
    command = ["git", "-C", str(REPO), "remote"]
    found = subprocess.run(command, capture_output=True, check=False)  # noqa: S603
    return bool(found.stdout.strip())


def main() -> int:
    if not _find_lib():
        print(
            "type guard: work-flow not found; set WORK_FLOW_LIB to the plugin's lib",
            file=sys.stderr,
        )
        return 2
    if not os.environ.get("CI") and not _has_remote():
        print("type guard: no remote yet, so nothing to compare with", file=sys.stderr)
        return 0
    # Imported by name: it is found only now, and type checkers do not see .claude/.
    wiring = importlib.import_module("work_flow.wiring")

    args = sys.argv[1:]
    if "--root" not in args:
        args = ["--root", str(REPO), *args]
    return int(wiring.run(["type-guard", *args]))


if __name__ == "__main__":
    sys.exit(main())
