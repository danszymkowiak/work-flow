"""Composition root: builds the io implementations and hands them to the workflows (ADR 0016)."""

import os
import sys
from pathlib import Path

from work_flow import __version__
from work_flow.entrypoints import cli
from work_flow.io import filesystem, git, process


def _plugin_root(package: Path) -> Path:
    """Return the plugin folder: the one holding the vendored copy, or the checkout's."""
    parent = package.parent
    if parent.name == "lib":  # <plugin>/lib/work_flow, the copy shipped in the plugin
        return parent.parent
    return parent.parent / "plugins" / "work-flow"  # <checkout>/src/work_flow


PLUGIN_ROOT = _plugin_root(Path(__file__).resolve().parent)


def build_context() -> cli.Context:
    """Wire the real io implementations into the CLI context."""
    return cli.Context(
        env=os.environ,
        home=Path.home(),
        read_text=filesystem.read_text_lossy,
        read_optional=filesystem.read_text_if_exists,
        filesystem=filesystem.LocalFilesystem(),
        plugin_root=PLUGIN_ROOT,
        read_stdin=sys.stdin.read,
        history=git.GitHistory(process.find_git()),
        branch_reader=git.GitBranch(process.find_git()),
        check_runner=process.ProcessRunner(process.find_bash()),
        change_reader=git.GitChanges(process.find_git()),
        python_tools=process.ProjectTools(),
        handoff_age=git.GitHandoff(process.find_git()).age,
    )


def run(argv: list[str]) -> int:
    """Run one command with the real io implementations; return the exit code."""
    return cli.run(argv, __version__, build_context())


def main() -> None:
    """Run the command-line interface."""
    sys.exit(run(sys.argv[1:]))
