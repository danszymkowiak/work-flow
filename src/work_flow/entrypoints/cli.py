"""Command-line interface."""

import argparse
import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from work_flow.domain.stop_check import parse_timeout
from work_flow.domain.sync import Kind, SyncError
from work_flow.domain.test_guard import is_push
from work_flow.workflows.check_decisions import BranchReader, check_decisions
from work_flow.workflows.check_on_stop import CheckRunner, check_on_stop
from work_flow.workflows.check_runtime import RuntimeCheckError, check_runtime
from work_flow.workflows.denylist_check import TextReader, check_files
from work_flow.workflows.guard_tests import History, guard_push, guard_stop
from work_flow.workflows.lint_backlog import lint_backlog
from work_flow.workflows.sync_plugin import Filesystem, sync_plugin

DENYLIST_ENV = "WORK_FLOW_DENYLIST"
DENYLIST_DEFAULT_NAME = ".work-flow-denylist"
BASE_BRANCH_ENV = "WORK_FLOW_BASE_BRANCH"
BASE_BRANCH_DEFAULT = "origin/main"
EXIT_BLOCK = 2
TIMEOUT_ENV = "WORK_FLOW_STOP_TIMEOUT"
PROJECT_DIR_ENV = "CLAUDE_PROJECT_DIR"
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
    history: History
    branch_reader: BranchReader
    check_runner: CheckRunner


def run(argv: list[str], version: str, context: Context) -> int:
    """Parse arguments and run the command; return the exit code."""
    parser = argparse.ArgumentParser(prog="work-flow")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version}")
    commands = parser.add_subparsers(dest="command")
    denylist = commands.add_parser("denylist-check", help="fail if any file contains a term from the denylist")
    denylist.add_argument("files", nargs="*")
    sync = commands.add_parser("sync", help="install the plugin into a repo by plain copy")
    sync.add_argument("--target", required=True, type=Path, help="repository to install into")
    sync.add_argument("--plugin", type=Path, default=context.plugin_root, help="plugin folder")
    sync.add_argument("--dry-run", action="store_true", help="print the changes only")
    backlog = commands.add_parser(
        "backlog-lint", help="fail if a backlog task is In Progress without acceptance criteria"
    )
    backlog.add_argument("--root", default=".", help="repository holding backlog/tasks")
    decisions = commands.add_parser("decision-check", help="fail if dependency or contract changes cite no decision")
    decisions.add_argument("--base", required=True, help="branch the change will merge into")
    decisions.add_argument("--root", default=".", help="repository to check")
    hook = commands.add_parser("hook", help="run a Claude Code hook (reads hook JSON on stdin)")
    hook.add_argument("name", choices=["push-guard", "stop-check", "session-start"])
    args = parser.parse_args(argv)
    if args.command == "hook":
        hooks = {"push-guard": _push_guard, "stop-check": _stop_check, "session-start": _session_start}
        return hooks[args.name](context)
    if args.command == "backlog-lint":
        return _backlog_lint(args.root, context)
    if args.command == "decision-check":
        return _decision_check(args.root, args.base, context)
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


def _backlog_lint(root: str, context: Context) -> int:
    problems = lint_backlog(root, context.filesystem)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


def _decision_check(root: str, base: str, context: Context) -> int:
    problems = check_decisions(root, base, context.branch_reader)
    if problems is None:
        print(f"decision check: cannot compare {root} with {base}", file=sys.stderr)
        return EXIT_INVALID
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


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


def _event(context: Context, hook: str) -> dict[str, object]:
    """Read the hook's JSON input; anything unreadable is an empty event, with a warning."""
    try:
        event = json.loads(context.read_stdin() or "{}")
    except ValueError as error:
        print(f"{hook}: hook input is not JSON ({error})", file=sys.stderr)
        return {}
    return event if isinstance(event, dict) else {}


def _push_guard(context: Context) -> int:
    event = _event(context, "test guard")
    tool_input = event.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or not is_push(command):
        return 0
    cwd = event.get("cwd")
    project_dir = cwd if isinstance(cwd, str) else context.env.get(PROJECT_DIR_ENV, ".")
    base = context.env.get(BASE_BRANCH_ENV) or BASE_BRANCH_DEFAULT
    reason, warning = guard_push(project_dir, base, context.history)
    if warning:
        print(warning, file=sys.stderr)
    if reason:
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
        print(json.dumps({"hookSpecificOutput": decision}))
    return 0


def _stop_check(context: Context) -> int:
    project_dir = context.env.get(PROJECT_DIR_ENV)
    if not project_dir:
        print(f"check on stop: {PROJECT_DIR_ENV} is not set; not checked", file=sys.stderr)
        return 0
    timeout, warning = parse_timeout(context.env.get(TIMEOUT_ENV))
    if warning:
        print(warning, file=sys.stderr)
    verdict = check_on_stop(project_dir, timeout, context.check_runner)
    if verdict.allow:
        if verdict.message:
            print(verdict.message, file=sys.stderr)
        base = context.env.get(BASE_BRANCH_ENV) or BASE_BRANCH_DEFAULT
        verdict = guard_stop(project_dir, base, context.history)
    if verdict.message:
        print(verdict.message, file=sys.stderr)
    if verdict.notice:
        print(json.dumps({"systemMessage": verdict.notice}))
    return 0 if verdict.allow else EXIT_BLOCK


def _session_start(context: Context) -> int:
    """Tell the user and the session when the project's vendored runtime is out of date; never block.

    SessionStart shows stderr only in debug output, so a failed check is a ``systemMessage`` too.
    """
    project_dir = context.env.get(PROJECT_DIR_ENV)
    if not project_dir:
        return 0
    try:
        warning = check_runtime(
            # Forward slashes on Windows too: the warning's command runs in bash.
            Path(project_dir).resolve().as_posix(),
            context.plugin_root.as_posix(),
            context.filesystem.read_tree,
            lambda path: context.read_optional(Path(path)),
        )
    except (OSError, ValueError, RuntimeCheckError) as error:
        print(json.dumps({"systemMessage": f"work-flow: runtime not checked ({error})"}))
        return 0
    if warning:
        output = {
            "systemMessage": warning,
            "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": warning},
        }
        print(json.dumps(output))
    return 0
