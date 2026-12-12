import os
from pathlib import Path

import pytest

from work_flow.adapters.process import find_on_path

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


def test_ignores_relative_and_empty_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
