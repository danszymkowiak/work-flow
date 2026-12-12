"""Composition root: builds adapters and hands them to use cases (ADR 0004)."""

import os
import sys
from datetime import date
from importlib.metadata import version
from pathlib import Path

from work_flow.adapters import filesystem, git, process
from work_flow.entrypoints import cli

# src/work_flow/bootstrap.py -> repository root, in a checkout of this repository.
PLUGIN_ROOT = Path(__file__).resolve().parents[2] / "plugins" / "qkit"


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
        check_runner=process.ProcessRunner(),
        run_command=process.run_shell,
        today=date.today,
    )


def main() -> None:
    """Run the command-line interface."""
    sys.exit(cli.run(sys.argv[1:], version("work-flow"), build_context()))
