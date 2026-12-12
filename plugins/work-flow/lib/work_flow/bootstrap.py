"""Composition root: builds adapters and hands them to use cases (ADR 0004)."""

import os
import sys
from datetime import date
from pathlib import Path

from work_flow import __version__
from work_flow.adapters import filesystem, git, process
from work_flow.entrypoints import cli


def _plugin_root(package: Path) -> Path:
    """Return the plugin folder: the one holding the vendored copy, or the checkout's."""
    parent = package.parent
    if parent.name == "lib":  # <plugin>/lib/work_flow, the copy shipped in the plugin
        return parent.parent
    return parent.parent / "plugins" / "work-flow"  # <checkout>/src/work_flow


PLUGIN_ROOT = _plugin_root(Path(__file__).resolve().parent)


def build_context() -> cli.Context:
    """Wire the real adapters into the CLI context."""
    return cli.Context(
        env=os.environ,
        home=Path.home(),
        read_text=filesystem.read_text_lossy,
        read_optional=filesystem.read_text_if_exists,
        filesystem=filesystem.LocalFilesystem(),
        plugin_root=PLUGIN_ROOT,
        read_stdin=sys.stdin.read,
        repository=git.GitRepository(),
        check_runner=process.ProcessRunner(process.find_bash()),
        run_command=process.run_shell,
        today=date.today,
    )


def main() -> None:
    """Run the command-line interface."""
    sys.exit(cli.run(sys.argv[1:], __version__, build_context()))
