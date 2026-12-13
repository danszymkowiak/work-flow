"""Fail if a branch changes dependencies or import contracts without citing a decision.

Usage: python scripts/decision_check.py --base origin/main [--root DIR]

The check lives in the work-flow package. This script finds it, in this order: the folder in
WORK_FLOW_LIB, the plain-copy install in .claude/work-flow/lib, or an installed work_flow.
Exit codes: 0 clean, 1 problems found, 2 work-flow not found or base not readable.
"""

import importlib.util
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _find_lib() -> bool:
    for lib in (os.environ.get("WORK_FLOW_LIB"), REPO / ".claude" / "work-flow" / "lib"):
        if lib and (Path(lib) / "work_flow").is_dir():
            sys.path.insert(0, str(lib))
            return True
    return importlib.util.find_spec("work_flow") is not None


def main() -> int:
    if not _find_lib():
        print(
            "decision check: work-flow not found; set WORK_FLOW_LIB to the plugin's lib folder",
            file=sys.stderr,
        )
        return 2
    from work_flow import bootstrap  # noqa: PLC0415 - importable only after _find_lib

    args = sys.argv[1:]
    if "--root" not in args:
        args = ["--root", str(REPO), *args]
    return bootstrap.run(["decision-check", *args])


if __name__ == "__main__":
    sys.exit(main())
