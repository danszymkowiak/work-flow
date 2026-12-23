"""Run project scripts as child processes."""

import os
import signal
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from work_flow.domain.stop_check import CheckRun, Outcome
from work_flow.domain.tool_config import CONFIG_FILES


def find_bash(os_name: str = os.name, environ: Mapping[str, str] = os.environ) -> str:
    """Return the bash to run scripts with.

    On Windows, plain ``bash`` on PATH is often the WSL stub in System32, which fails when no
    Linux distribution is installed, so Git for Windows' own bash is preferred. ``os_name``
    and ``environ`` default to this machine's, so the Windows choice can be tested anywhere.
    """
    if os_name == "nt":
        git = find_git(os_name, environ)
        if git is not None:
            for root in Path(git).resolve().parents[1:3]:
                for bash in (root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"):
                    if bash.is_file():
                        return str(bash)
        # Git through a shim (Scoop), MSYS2 or Cygwin: the first bash on PATH that is not
        # the WSL stub. A bare "bash" would make CreateProcess search System32 first.
        on_path = find_on_path(environ.get("PATH", ""))
        if on_path is not None:
            return on_path
    return "bash"


def find_git(os_name: str = os.name, environ: Mapping[str, str] = os.environ) -> str | None:
    """Return git to run: on Windows its full path from PATH (never the checked repository)."""
    if os_name == "nt":
        return find_on_path(environ.get("PATH", ""), "git.exe")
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
        return _run([self._bash, script, "--fast"], cwd, timeout)


def _run(command: list[str], cwd: str, timeout: int) -> CheckRun:
    """Run a command, killing it and its children after ``timeout`` seconds."""
    with subprocess.Popen(  # noqa: S603 - the project's own check script, mypy or ruff
        command,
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
            kill_tree(process.pid)
            process.communicate()
            return CheckRun(Outcome.TIMED_OUT, "")
    outcome = Outcome.PASSED if process.returncode == 0 else Outcome.FAILED
    return CheckRun(outcome, output, process.returncode)


class ProjectTools:
    """Runs mypy and ruff from the project's virtual environment.

    mypy only from there: another environment's mypy cannot see the project's dependencies and
    would report imports that are fine. ruff reads single files, so one on PATH will do.
    """

    def __init__(self, os_name: str = os.name, environ: Mapping[str, str] = os.environ) -> None:
        """Take the platform and environment, so that a test can choose them."""
        self._os_name = os_name
        self._environ = environ

    def configs(self, folder: str) -> dict[str, str]:
        """Return the tool configuration files in ``folder``, by name."""
        found: dict[str, str] = {}
        for name in CONFIG_FILES:
            try:
                found[name] = (Path(folder) / name).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
        return found

    def mypy(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        """Run the project's mypy, or return ``None`` when it has none."""
        found = self._installed(project_dir, "mypy")
        return None if found is None else self._start(found, args, project_dir, timeout)

    def ruff(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        """Run the project's ruff, or the one on PATH, or return ``None`` when there is none."""
        name = self._file_name("ruff")
        found = self._installed(project_dir, "ruff") or find_on_path(self._environ.get("PATH", ""), name)
        return None if found is None else self._start(found, args, project_dir, timeout)

    def _file_name(self, tool: str) -> str:
        return f"{tool}.exe" if self._os_name == "nt" else tool

    def _installed(self, project_dir: str, tool: str) -> str | None:
        folders = [Path(project_dir) / ".venv"]
        if active := self._environ.get("VIRTUAL_ENV"):
            folders.append(Path(active))
        for folder in folders:
            path = folder / ("Scripts" if self._os_name == "nt" else "bin") / self._file_name(tool)
            if path.is_file():
                return str(path.absolute())
        return None

    def _start(self, tool: str, args: tuple[str, ...], cwd: str, timeout: int) -> CheckRun | None:
        try:
            return _run([tool, *args], cwd, timeout)
        except OSError:  # a virtual environment whose interpreter is gone
            return None


class Run(Protocol):
    """The part of ``subprocess.run`` that ``kill_tree`` uses."""

    def __call__(self, args: list[str], *, capture_output: bool, check: bool) -> object:
        """Run ``args``."""
        ...


def kill_tree(
    pid: int,
    os_name: str = os.name,
    environ: Mapping[str, str] = os.environ,
    run: Run = subprocess.run,
) -> None:
    """Kill a process and its children: its process group on POSIX, ``taskkill /T`` on Windows."""
    if os_name != "nt":
        os.killpg(pid, signal.SIGKILL)
    else:
        system = environ.get("SYSTEMROOT") or r"C:\Windows"
        taskkill = str(Path(system) / "System32" / "taskkill.exe")
        run(  # fixed command, pid from our own child
            [taskkill, "/F", "/T", "/PID", str(pid)],
            capture_output=True,
            check=False,
        )
