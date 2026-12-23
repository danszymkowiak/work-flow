"""Runtime stamp: tell a project when its vendored runtime differs from the plugin's (TASK-65).

Setup copies the plugin's ``lib/work_flow`` into a project's ``.claude/work-flow/lib`` and writes
the copy's stamp beside it. The plugin's manifest has no version, so the stamp is a content hash.
``scaffold.py`` imports this module from the plugin's runtime, so both sides hash the same way.
The session-start hook hashes the project's copy itself, so a hand-edited copy is caught too;
the stamp file marks a project that vendors the runtime.
"""

import hashlib
import shlex
from collections.abc import Mapping

RUNTIME_DIR = ".claude/work-flow/lib"
STAMP_PATH = f"{RUNTIME_DIR}/STAMP"


def _counts(path: str) -> bool:
    """Bytecode is a by-product of running the code, not part of it."""
    return "__pycache__" not in path.split("/") and not path.endswith(".pyc")


def runtime_stamp(files: Mapping[str, bytes]) -> str:
    """Hash the runtime's files, keyed by POSIX path, ignoring bytecode and line endings."""
    digest = hashlib.sha256()
    for path in sorted(p for p in files if _counts(p)):
        content = files[path].replace(b"\r\n", b"\n")  # a Windows checkout may convert endings
        digest.update(path.encode("utf-8", "surrogatepass") + b"\0")
        digest.update(hashlib.sha256(content).digest())
    return digest.hexdigest()


def refresh_command(plugin_root: str, project_dir: str) -> str:
    """Return the shell command that refreshes the project's runtime from this plugin."""
    scaffold = f"{plugin_root}/skills/setup/scaffold.py"
    return f"uv run --python '>=3.13' --no-project {shlex.quote(scaffold)} runtime {shlex.quote(project_dir)}"


def stamp_warning(project_stamp: str | None, plugin_stamp: str, refresh: str) -> str | None:
    """Return the warning for a project whose stamp differs from the plugin's, else ``None``."""
    if project_stamp is None or project_stamp == plugin_stamp:
        return None
    return (
        f"work-flow: this project's {RUNTIME_DIR} differs from the installed plugin's runtime. "
        f"Refresh it with `{refresh}` (it replaces {RUNTIME_DIR}/work_flow and rewrites {STAMP_PATH}), "
        'then commit both; see the setup skill\'s "Keeping the runtime current".'
    )
