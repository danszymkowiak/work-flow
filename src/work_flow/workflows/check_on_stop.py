"""Use case: run the project's fast checks when a session tries to stop."""

import posixpath
from typing import Protocol

from work_flow.domain.stop_check import CHECK_SCRIPT, CheckRun, stop_verdict
from work_flow.domain.test_guard import Verdict


class CheckRunner(Protocol):
    """Finds and runs the check script."""

    def exists(self, path: str) -> bool:
        """Whether the file exists."""
        ...

    def run(self, script: str, cwd: str, timeout: int) -> CheckRun:
        """Run ``script --fast`` in ``cwd``, stopping it after ``timeout`` seconds."""
        ...


def check_on_stop(project_dir: str, timeout: int, runner: CheckRunner) -> Verdict:
    """Run ``scripts/check.sh --fast`` if the project has one, and judge the result."""
    script = posixpath.join(project_dir, CHECK_SCRIPT)
    run = runner.run(script, project_dir, timeout) if runner.exists(script) else None
    return stop_verdict(run, timeout=timeout)
