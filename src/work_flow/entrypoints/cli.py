"""Command-line interface."""

import argparse
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from work_flow.application.denylist_check import TextReader, check_files

DENYLIST_ENV = "QKIT_DENYLIST"
DENYLIST_DEFAULT_NAME = ".qkit-denylist"


@dataclass(frozen=True)
class Context:
    """What the CLI needs from the outside world, built by the composition root."""

    env: Mapping[str, str]
    home: Path
    read_text: TextReader
    read_optional: Callable[[Path], str | None]


def run(argv: list[str], version: str, context: Context) -> int:
    """Parse arguments and run the command; return the exit code."""
    parser = argparse.ArgumentParser(prog="work-flow")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version}")
    commands = parser.add_subparsers(dest="command")
    denylist = commands.add_parser(
        "denylist-check", help="fail if any file contains a term from the denylist"
    )
    denylist.add_argument("files", nargs="*")
    args = parser.parse_args(argv)
    if args.command == "denylist-check":
        return _denylist_check(args.files, context)
    return 0


def _denylist_check(files: list[str], context: Context) -> int:
    path = Path(context.env.get(DENYLIST_ENV) or context.home / DENYLIST_DEFAULT_NAME)
    report = check_files(files, context.read_optional(path), context.read_text)
    for warning in report.warnings:
        print(f"warning: {warning} ({path})", file=sys.stderr)
    for match in report.matches:
        print(f"{match.path}:{match.line}: denied term {match.term!r}", file=sys.stderr)
    return 1 if report.failed else 0
