"""Run project scripts as child processes."""

import os
import shutil
import signal
import subprocess
from pathlib import Path

from work_flow.application.memory_report import CommandFailedError
from work_flow.domain.stop_check import CheckRun, Outcome


def find_bash() -> str:
    """Return the bash to run scripts with.

    On Windows, plain ``bash`` on PATH is often the WSL stub in System32, which fails when no
    Linux distribution is installed, so Git for Windows' own bash is preferred.
    """
    if os.name == "nt":
        git = shutil.which("git")
        if git is not None:
            for root in Path(git).resolve().parents[1:3]:
                for bash in (root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"):
                    if bash.is_file():
                        return str(bash)
    return "bash"


class ProcessRunner:
    """Runs the check script with bash, killing it and its children on timeout."""

    def __init__(self, bash: str = "bash") -> None:
        """Use ``bash`` (a command on PATH or a full path) to run scripts."""
        self._bash = bash

    def exists(self, path: str) -> bool:
        """Whether the file exists."""
        return Path(path).is_file()

    def run(self, script: str, cwd: str, timeout: int) -> CheckRun:
        """Run ``script --fast`` in ``cwd``, stopping it after ``timeout`` seconds."""
        with subprocess.Popen(  # noqa: S603 - runs the project's own check script
            [self._bash, script, "--fast"],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            start_new_session=True,
        ) as process:
            try:
                output, _ = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                _kill_tree(process.pid)
                process.communicate()
                return CheckRun(Outcome.TIMED_OUT, "")
        outcome = Outcome.PASSED if process.returncode == 0 else Outcome.FAILED
        return CheckRun(outcome, output)


def _kill_tree(pid: int) -> None:
    """Kill a process and its children: its process group on POSIX, ``taskkill /T`` on Windows."""
    if hasattr(os, "killpg"):
        os.killpg(pid, signal.SIGKILL)
    else:
        subprocess.run(  # noqa: S603 - fixed command, pid from our own child
            ["taskkill", "/F", "/T", "/PID", str(pid)],  # noqa: S607 - a Windows system tool
            capture_output=True,
            check=False,
        )


def run_shell(command: str) -> str:
    """Run a user-configured shell command and return its output; raise ``CommandFailedError``."""
    result = subprocess.run(  # noqa: S602 - the command is the user's own configuration
        command, shell=True, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise CommandFailedError(
            f"{command!r} exited with {result.returncode}: {result.stderr.strip()[-500:]}"
        )
    return result.stdout
