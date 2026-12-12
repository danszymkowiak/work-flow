"""Command-line interface."""

import argparse
import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from work_flow.application.check_on_stop import CheckRunner, check_on_stop
from work_flow.application.denylist_check import TextReader, check_files
from work_flow.application.guard_edit import Repository, guard_edit
from work_flow.application.memory_report import CommandFailedError, CommandRunner, memory_report
from work_flow.application.sync_plugin import Filesystem, sync_plugin
from work_flow.domain.memory import MemoryFormatError, parse_promote_hits
from work_flow.domain.stop_check import parse_timeout
from work_flow.domain.sync import Kind, SyncError

DENYLIST_ENV = "WORK_FLOW_DENYLIST"
DENYLIST_DEFAULT_NAME = ".work-flow-denylist"
BASE_BRANCH_ENV = "WORK_FLOW_BASE_BRANCH"
BASE_BRANCH_DEFAULT = "origin/main"
EXIT_BLOCK = 2
TIMEOUT_ENV = "WORK_FLOW_STOP_TIMEOUT"
PROJECT_DIR_ENV = "CLAUDE_PROJECT_DIR"
MEMORY_CMD_ENV = "WORK_FLOW_MEMORY_CMD"
PROMOTE_HITS_ENV = "WORK_FLOW_PROMOTE_HITS"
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
    read_stdin: Callable[[], str]
    repository: Repository
    check_runner: CheckRunner
    run_command: CommandRunner
    today: Callable[[], date]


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
    hook = commands.add_parser("hook", help="run a Claude Code hook (reads hook JSON on stdin)")
    hook.add_argument("name", choices=["test-guard", "stop-check"])
    commands.add_parser(
        "memory-report",
        help=f"propose memory entries to promote, expire or re-check (${MEMORY_CMD_ENV})",
    )
    args = parser.parse_args(argv)
    if args.command == "memory-report":
        return _memory_report(context)
    if args.command == "hook":
        return _test_guard(context) if args.name == "test-guard" else _stop_check(context)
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
                f"conflict: {action.path} exists and was not created by work-flow; left unchanged",
                file=sys.stderr,
            )
        else:
            print(f"{prefix}{action.kind}: {action.path}")
    if not actions:
        print("up to date")
    return EXIT_CONFLICT if any(a.kind is Kind.CONFLICT for a in actions) else 0


def _test_guard(context: Context) -> int:
    try:
        event = json.loads(context.read_stdin())
    except ValueError as error:
        print(f"test guard: hook input is not JSON ({error}); allowed", file=sys.stderr)
        return 0
    tool_input = event.get("tool_input") if isinstance(event, dict) else None
    if not isinstance(tool_input, dict):
        print("test guard: hook input has no tool_input; allowed", file=sys.stderr)
        return 0
    base = context.env.get(BASE_BRANCH_ENV) or BASE_BRANCH_DEFAULT
    verdict = guard_edit(str(event.get("tool_name", "")), tool_input, base, context.repository)
    if verdict.message:
        print(verdict.message, file=sys.stderr)
    return 0 if verdict.allow else EXIT_BLOCK


def _stop_check(context: Context) -> int:
    project_dir = context.env.get(PROJECT_DIR_ENV)
    if not project_dir:
        print(f"check on stop: {PROJECT_DIR_ENV} is not set; not checked", file=sys.stderr)
        return 0
    timeout, warning = parse_timeout(context.env.get(TIMEOUT_ENV))
    if warning:
        print(warning, file=sys.stderr)
    verdict = check_on_stop(project_dir, timeout, context.check_runner)
    if verdict.message:
        print(verdict.message, file=sys.stderr)
    return 0 if verdict.allow else EXIT_BLOCK


def _memory_report(context: Context) -> int:
    promote_hits, warning = parse_promote_hits(context.env.get(PROMOTE_HITS_ENV))
    if warning:
        print(warning, file=sys.stderr)
    command = context.env.get(MEMORY_CMD_ENV)
    try:
        rows = memory_report(command, context.today(), promote_hits, context.run_command)
    except (MemoryFormatError, CommandFailedError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_INVALID
    if rows:
        print("| id | proposal | destination | memory |")
        print("|---|---|---|---|")
    for row in rows:
        text = row.text.replace("|", "\\|").replace("\n", " ")
        print(f"| {row.entry_id} | {row.proposal.label} | {row.proposal.destination} | {text} |")
    return 0
