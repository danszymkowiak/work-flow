"""Command-line interface."""

import argparse
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from work_flow.application.denylist_check import TextReader, check_files
from work_flow.application.sync_plugin import Filesystem, sync_plugin
from work_flow.domain.sync import Kind, SyncError

DENYLIST_ENV = "QKIT_DENYLIST"
DENYLIST_DEFAULT_NAME = ".qkit-denylist"
EXIT_CONFLICT = 1
EXIT_INVALID = 2


@dataclass(frozen=True)
class Context:
    """What the CLI needs from the outside world, built by the composition root."""

    env: Mapping[str, str]
    home: Path
    read_text: TextReader
    read_optional: Callable[[Path], str | None]
    filesystem: Filesystem
    plugin_root: Path


def run(argv: list[str], version: str, context: Context) -> int:
    """Parse arguments and run the command; return the exit code."""
    parser = argparse.ArgumentParser(prog="work-flow")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version}")
    commands = parser.add_subparsers(dest="command")
    denylist = commands.add_parser(
        "denylist-check", help="fail if any file contains a term from the denylist"
    )
    denylist.add_argument("files", nargs="*")
    sync = commands.add_parser("sync", help="install the plugin into a repo by plain copy")
    sync.add_argument("--target", required=True, type=Path, help="repository to install into")
    sync.add_argument("--plugin", type=Path, default=context.plugin_root, help="plugin folder")
    sync.add_argument("--dry-run", action="store_true", help="print the changes only")
    args = parser.parse_args(argv)
    if args.command == "denylist-check":
        return _denylist_check(args.files, context)
    if args.command == "sync":
        return _sync(args.plugin, args.target, context, dry_run=args.dry_run)
    return 0


def _denylist_check(files: list[str], context: Context) -> int:
    path = Path(context.env.get(DENYLIST_ENV) or context.home / DENYLIST_DEFAULT_NAME)
    report = check_files(files, context.read_optional(path), context.read_text)
    for warning in report.warnings:
        print(f"warning: {warning} ({path})", file=sys.stderr)
    for match in report.matches:
        print(f"{match.path}:{match.line}: denied term {match.term!r}", file=sys.stderr)
    return 1 if report.failed else 0


def _sync(plugin: Path, target: Path, context: Context, *, dry_run: bool) -> int:
    try:
        actions = sync_plugin(str(plugin), str(target), context.filesystem, dry_run=dry_run)
    except SyncError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_INVALID
    prefix = "would " if dry_run else ""
    for action in actions:
        if action.kind is Kind.CONFLICT:
            print(
                f"conflict: {action.path} exists and was not created by qkit; left unchanged",
                file=sys.stderr,
            )
        else:
            print(f"{prefix}{action.kind}: {action.path}")
    if not actions:
        print("up to date")
    return EXIT_CONFLICT if any(a.kind is Kind.CONFLICT for a in actions) else 0
