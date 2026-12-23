import os
import subprocess
from pathlib import Path

import pytest

from work_flow.io.process import find_bash, find_git, find_on_path, kill_tree

pytestmark = pytest.mark.integration


def make_bash(folder: Path) -> Path:
    folder.mkdir(parents=True)
    bash = folder / "bash.exe"
    bash.write_text("")
    return bash


def test_skips_wsl_stub_folders_and_takes_the_next_bash(tmp_path: Path) -> None:
    make_bash(tmp_path / "System32")
    make_bash(tmp_path / "WindowsApps")
    real = make_bash(tmp_path / "scoop" / "shims")
    path = os.pathsep.join(str(tmp_path / p) for p in ["System32", "WindowsApps", "scoop/shims"])

    assert find_on_path(path) == str(real)


def test_ignores_relative_and_empty_entries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    make_bash(tmp_path / "repo")
    monkeypatch.chdir(tmp_path)

    assert find_on_path(os.pathsep.join(["", ".", "repo"])) is None


def test_none_when_no_bash(tmp_path: Path) -> None:
    assert find_on_path(str(tmp_path)) is None


def test_quoted_entries_are_read(tmp_path: Path) -> None:
    real = make_bash(tmp_path / "Git" / "bin")

    assert find_on_path(f'"{tmp_path / "Git" / "bin"}"') == str(real)


def test_finds_other_names(tmp_path: Path) -> None:
    folder = tmp_path / "Git" / "cmd"
    folder.mkdir(parents=True)
    (folder / "git.exe").write_text("")

    assert find_on_path(str(folder), "git.exe") == str(folder / "git.exe")


def make_git(folder: Path) -> Path:
    folder.mkdir(parents=True)
    git = folder / "git.exe"
    git.write_text("")
    return git


def windows_env(*folders: Path) -> dict[str, str]:
    return {"PATH": os.pathsep.join(str(f) for f in folders)}


def test_find_bash_on_windows_prefers_git_bin_bash(tmp_path: Path) -> None:
    root = tmp_path / "Git"
    git = make_git(root / "cmd")
    bash = make_bash(root / "bin")
    make_bash(root / "usr" / "bin")
    make_bash(tmp_path / "shims")

    found = find_bash("nt", windows_env(tmp_path / "shims", git.parent))

    assert found == str(bash.resolve())


def test_find_bash_on_windows_then_git_usr_bin_bash(tmp_path: Path) -> None:
    root = tmp_path / "Git"
    git = make_git(root / "cmd")
    bash = make_bash(root / "usr" / "bin")
    make_bash(tmp_path / "shims")

    found = find_bash("nt", windows_env(tmp_path / "shims", git.parent))

    assert found == str(bash.resolve())


def test_find_bash_on_windows_finds_git_two_levels_down(tmp_path: Path) -> None:
    root = tmp_path / "Git"
    git = make_git(root / "mingw64" / "bin")
    bash = make_bash(root / "usr" / "bin")

    assert find_bash("nt", windows_env(git.parent)) == str(bash.resolve())


def test_find_bash_on_windows_looks_only_one_and_two_levels_above_git(tmp_path: Path) -> None:
    git = make_git(tmp_path / "top" / "Git" / "cmd")
    make_bash(git.parent / "bin")
    make_bash(tmp_path / "bin")

    assert find_bash("nt", windows_env(git.parent)) == "bash"


def test_find_bash_on_windows_then_first_non_wsl_bash_on_path(tmp_path: Path) -> None:
    git = make_git(tmp_path / "scoop" / "shims")
    make_bash(tmp_path / "System32")
    bash = make_bash(tmp_path / "msys64" / "usr" / "bin")
    make_bash(tmp_path / "later")
    env = windows_env(git.parent, tmp_path / "System32", bash.parent, tmp_path / "later")

    assert find_bash("nt", env) == str(bash)


def test_find_bash_on_windows_without_git_takes_bash_on_path(tmp_path: Path) -> None:
    bash = make_bash(tmp_path / "cygwin" / "bin")

    assert find_bash("nt", windows_env(bash.parent)) == str(bash)


def test_find_bash_on_windows_falls_back_to_bash(tmp_path: Path) -> None:
    make_bash(tmp_path / "System32")

    assert find_bash("nt", windows_env(tmp_path / "System32")) == "bash"
    assert find_bash("nt", {}) == "bash"


# "java" sorts before "nt": the check must be equality, not an ordering.
@pytest.mark.parametrize("os_name", ["posix", "java"])
def test_find_bash_elsewhere_is_bash(tmp_path: Path, os_name: str) -> None:
    git = make_git(tmp_path / "Git" / "cmd")
    make_bash(tmp_path / "Git" / "bin")

    assert find_bash(os_name, windows_env(git.parent, tmp_path / "Git" / "bin")) == "bash"


def test_find_git_on_windows_is_git_exe_from_path(tmp_path: Path) -> None:
    git = make_git(tmp_path / "Git" / "cmd")

    assert find_git("nt", windows_env(tmp_path / "System32", git.parent)) == str(git)
    assert find_git("nt", windows_env(tmp_path)) is None
    assert find_git("nt", {}) is None


@pytest.mark.parametrize("os_name", ["posix", "java"])
def test_find_git_elsewhere_is_git(tmp_path: Path, os_name: str) -> None:
    make_git(tmp_path / "Git" / "cmd")

    assert find_git(os_name, windows_env(tmp_path / "Git" / "cmd")) == "git"


# Far above any pid_max, so a wrong branch calling os.killpg cannot hit a real process.
NO_SUCH_PID = 2**30


class FakeRun:
    def __init__(self) -> None:
        self.calls: list[tuple[list[str], dict[str, bool]]] = []

    def __call__(self, args: list[str], *, capture_output: bool, check: bool) -> subprocess.CompletedProcess[bytes]:
        self.calls.append((args, {"capture_output": capture_output, "check": check}))
        return subprocess.CompletedProcess(args, 0)


def taskkill_args(system_root: str) -> list[str]:
    taskkill = str(Path(system_root) / "System32" / "taskkill.exe")
    return [taskkill, "/F", "/T", "/PID", str(NO_SUCH_PID)]


@pytest.mark.parametrize(
    ("environ", "system_root"),
    [
        ({"SYSTEMROOT": r"D:\Win"}, r"D:\Win"),
        ({}, r"C:\Windows"),
        ({"SYSTEMROOT": ""}, r"C:\Windows"),
    ],
)
def test_kill_tree_on_windows_runs_taskkill(environ: dict[str, str], system_root: str) -> None:
    run = FakeRun()

    kill_tree(NO_SUCH_PID, "nt", environ, run)

    assert run.calls == [(taskkill_args(system_root), {"capture_output": True, "check": False})]
