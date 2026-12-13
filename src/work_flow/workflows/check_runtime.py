"""Use case: at session start, warn when the project's vendored runtime differs from the plugin's."""

import posixpath
from collections.abc import Callable

from work_flow.domain.runtime_stamp import RUNTIME_DIR, STAMP_PATH, refresh_command, runtime_stamp, stamp_warning

PLUGIN_LIB = "lib"
PACKAGE = "work_flow"


class RuntimeCheckError(Exception):
    """The plugin's own runtime could not be read, so nothing can be compared."""


def _normal(path: str) -> str:
    return posixpath.normpath(path.replace("\\", "/"))


def check_runtime(
    project_dir: str,
    plugin_root: str,
    read_tree: Callable[[str, str], dict[str, bytes]],
    read_optional: Callable[[str], str | None],
) -> str | None:
    """Compare the hash of the project's copy with the plugin's runtime.

    The stamp file marks a project that vendors the runtime; a project without one is skipped.
    The copy itself is hashed rather than the stamp trusted, so a hand edit is caught too.
    A plain-copy install (``work-flow sync``) runs from the project's own copy: nothing to compare.
    """
    if read_optional(posixpath.join(project_dir, STAMP_PATH)) is None:
        return None
    project_lib = posixpath.join(project_dir, RUNTIME_DIR)
    plugin_lib = posixpath.join(plugin_root, PLUGIN_LIB)
    if _normal(project_lib) == _normal(plugin_lib):
        return None
    plugin = read_tree(plugin_lib, PACKAGE)
    if not plugin:
        raise RuntimeCheckError(f"the plugin has no runtime at {plugin_lib}/{PACKAGE}")
    project = runtime_stamp(read_tree(project_lib, PACKAGE))
    return stamp_warning(project, runtime_stamp(plugin), refresh_command(plugin_root, project_dir))
