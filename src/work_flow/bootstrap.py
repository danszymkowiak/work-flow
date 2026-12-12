"""Composition root: builds adapters and hands them to use cases (ADR 0004)."""

import os
import sys
from importlib.metadata import version
from pathlib import Path

from work_flow.adapters import filesystem
from work_flow.entrypoints import cli


def main() -> None:
    """Run the command-line interface."""
    context = cli.Context(
        env=os.environ,
        home=Path.home(),
        read_text=filesystem.read_text_lossy,
        read_optional=filesystem.read_text_if_exists,
    )
    sys.exit(cli.run(sys.argv[1:], version("work-flow"), context))
