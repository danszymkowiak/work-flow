"""Composition root: builds adapters and hands them to use cases (ADR 0004)."""

import sys
from importlib.metadata import version

from __PACKAGE__.entrypoints import cli


def main() -> None:
    """Run the command-line interface."""
    sys.exit(cli.run(sys.argv[1:], version("__PROJECT__")))
