"""Run project scripts as child processes."""

import os
import signal
import subprocess
from pathlib import Path

from work_flow.domain.stop_check import CheckRun, Outcome


def find_bash() -> str:
    """Return the bash to run scripts with.

    On Windows, plain ``bash`` on PATH is often the WSL stub in System32, which fails when no
    Linux distribution is installed, so Git for Windows' own bash is preferred.
    """
    if os.name == "nt":
        path = os.environ.get("PATH", "")
        git = find_git()
        if git is not None:
            for root in Path(git).resolve().parents[1:3]:
                for bash in (root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"):
                    if bash.is_file():
                        return str(bash)
        # Git through a shim (Scoop), MSYS2 or Cygwin: the first bash on PATH that is not
        # the WSL stub. A bare "bash" would make CreateProcess search System32 first.
        on_path = find_on_path(path)
        if on_path is not None:
            return on_path
    return "bash"


def find_git() -> str | None:
    """Return git to run: on Windows its full path from PATH (never the checked repository)."""
    if os.name == "nt":
        return find_on_path(os.environ.get("PATH", ""), "git.exe")
    return "git"


# Folders that hold the WSL launcher (bash.exe) rather than a real bash.
_WSL_STUB_FOLDERS = frozenset({"system32", "syswow64", "sysnative", "windowsapps"})


def find_on_path(path: str, name: str = "bash.exe") -> str | None:
    """Return the first ``name`` in an absolute ``path`` folder, skipping WSL stub folders.

    Walks PATH itself instead of using ``shutil.which``, which on Windows also searches the
    current directory, here the repository being checked.
    """
    for raw in path.split(os.pathsep):
        entry = raw.strip().strip('"')
        folder = Path(entry)
        if not entry or not folder.is_absolute() or folder.name.lower() in _WSL_STUB_FOLDERS:
            continue
        candidate = folder / name
        if candidate.is_file():
            return str(candidate)
    return None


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
        system = os.environ.get("SYSTEMROOT") or r"C:\Windows"
        taskkill = str(Path(system) / "System32" / "taskkill.exe")
        subprocess.run(  # noqa: S603 - fixed command, pid from our own child
            [taskkill, "/F", "/T", "/PID", str(pid)],
            capture_output=True,
            check=False,
        )
