"""Use case: run the project's fast checks when a session tries to stop."""

import posixpath
from dataclasses import replace
from typing import Protocol

from work_flow.domain.python_tools import (
    MAX_STOP_BLOCKS,
    limit_blocks,
    mypy_arguments,
    mypy_verdict,
    notice_key,
)
from work_flow.domain.stop_check import CHECK_SCRIPT, CheckRun, stop_verdict
from work_flow.domain.test_guard import Verdict
from work_flow.domain.type_guard import is_python
from work_flow.workflows.guard_types import Changes, Reported


class CheckRunner(Protocol):
    """Finds and runs the check script."""

    def exists(self, path: str) -> bool:
        """Whether the file exists."""
        ...

    def run(self, script: str, cwd: str, timeout: int) -> CheckRun:
        """Run ``script --fast`` in ``cwd``, stopping it after ``timeout`` seconds."""
        ...


class PythonTools(Protocol):
    """Runs the project's own mypy and ruff."""

    def configs(self, folder: str) -> dict[str, str]:
        """Return the tool configuration files in ``folder``, by name."""
        ...

    def mypy(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        """Run mypy in ``project_dir``, or return ``None`` when the project has none."""
        ...

    def ruff(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        """Run ruff in ``project_dir``, or return ``None`` when there is none."""
        ...


class StopBlocks(Protocol):
    """Counts how often in a row a session's stop was blocked."""

    def stop_blocks(self, project_dir: str, session: str) -> int:
        """Return the count."""
        ...

    def set_stop_blocks(self, project_dir: str, session: str, count: int) -> bool:
        """Remember the count; tell whether that worked."""
        ...


def check_on_stop(project_dir: str, timeout: int, runner: CheckRunner) -> Verdict:
    """Run ``scripts/check.sh --fast`` if the project has one, and judge the result."""
    script = posixpath.join(project_dir, CHECK_SCRIPT)
    run = runner.run(script, project_dir, timeout) if runner.exists(script) else None
    return stop_verdict(run, timeout=timeout)


def check_types_on_stop(
    project_dir: str, timeout: int, changes: Changes, tools: PythonTools, history: Reported
) -> Verdict:
    """Run mypy when Python or its configuration changed; a notice is shown only once."""
    if not changes.snapshot.after:
        return Verdict(allow=True)
    changed = frozenset(path for path in changes.snapshot.after if is_python(path))
    args = mypy_arguments(tools.configs(project_dir), changed)
    run = None if args is None else tools.mypy(project_dir, args, timeout)
    if run is None:
        return Verdict(allow=True)
    verdict = mypy_verdict(run, changed, timeout=timeout)
    if verdict.notice:
        key = notice_key(verdict.notice)
        if key in history.reported(project_dir):
            return replace(verdict, notice=None)
        history.record(project_dir, frozenset({key}))
    return verdict


def bound_stop(verdict: Verdict, project_dir: str, session: str, blocks: StopBlocks, *, active: bool) -> Verdict:
    """Count this block and let the stop through when there were too many in a row.

    ``active``: Claude is already going on because of a stop hook. Where the count cannot be kept
    (no git, a read-only folder), one block is the limit.
    """
    if verdict.allow:
        return verdict
    count = blocks.stop_blocks(project_dir, session) if active else 0
    bounded = limit_blocks(verdict, count)
    if not bounded.allow and not blocks.set_stop_blocks(project_dir, session, count + 1) and active:
        return limit_blocks(verdict, MAX_STOP_BLOCKS)
    return bounded


def bound_guard(verdict: Verdict, project_dir: str, session: str, blocks: StopBlocks, *, active: bool) -> Verdict:
    """Let a guard's repeated block through when nothing can be remembered.

    The guards block once per finding, which holds only while what they reported can be kept.
    """
    if verdict.allow or not active:
        return verdict
    kept = blocks.set_stop_blocks(project_dir, session, blocks.stop_blocks(project_dir, session))
    return verdict if kept else limit_blocks(verdict, MAX_STOP_BLOCKS)
