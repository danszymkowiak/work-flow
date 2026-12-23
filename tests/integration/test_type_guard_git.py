"""The type guard and the Python hooks against real git, mypy and ruff."""

import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from work_flow import wiring
from work_flow.domain.stop_check import Outcome
from work_flow.domain.type_guard import REASONS_PATH, find
from work_flow.entrypoints import cli
from work_flow.io.git import _SESSIONS_KEPT, GitChanges, GitHistory
from work_flow.io.process import ProjectTools, find_git

pytestmark = pytest.mark.integration

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
CONFIG = '[tool.mypy]\nstrict = true\nfiles = ["src"]\n\n[tool.ruff.lint]\nselect = ["F", "B"]\n'
CODE = "def f(x: int) -> int:\n    return x\n"
IGNORE = "y: int = f('a')  # type: ignore[arg-type]\n"


def git(repo: Path, *args: str) -> None:
    subprocess.run([*GIT, "-C", str(repo), *args], check=True, capture_output=True)  # noqa: S603


def commit(repo: Path, message: str = "change") -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(CODE)
    (root / "pyproject.toml").write_text(CONFIG)
    (root / ".gitignore").write_text(".venv/\n.mypy_cache/\n.ruff_cache/\n")
    git(root, "init", "-q", "-b", "main")
    commit(root, "base")
    git(root, "switch", "-q", "-c", "work")
    return root


def found(repo: Path, *, worktree: bool, base: str = "main") -> list[str]:
    changes = GitChanges(find_git()).changes(str(repo), base, worktree=worktree)
    assert changes is not None
    return [str(finding) for finding in find(changes.snapshot)]


def test_untracked_and_uncommitted_files_count_at_stop_only(repo: Path) -> None:
    (repo / "src" / "new é.py").write_text(IGNORE)

    assert found(repo, worktree=True) == [f"src/new é.py: ignore added: {IGNORE.strip()}"]
    assert found(repo, worktree=False) == []


def test_committed_changes_are_found_from_a_subfolder_too(repo: Path) -> None:
    (repo / "src" / "a.py").write_text(CODE + IGNORE, newline="\r\n")
    commit(repo)

    assert found(repo, worktree=False) == [f"src/a.py: ignore added: {IGNORE.strip()}"]
    assert found(repo / "src", worktree=False) == [f"a.py: ignore added: {IGNORE.strip()}"]


def test_a_deleted_file_and_a_later_change_on_main_are_no_findings(repo: Path) -> None:
    git(repo, "switch", "-q", "main")
    (repo / "src" / "b.py").write_text(IGNORE)
    commit(repo)
    git(repo, "switch", "-q", "work")
    (repo / "src" / "a.py").unlink()
    commit(repo)

    assert found(repo, worktree=False) == []


def test_a_new_config_file_is_compared_with_the_one_it_overrides(repo: Path) -> None:
    (repo / "mypy.ini").write_text("[mypy]\nfiles = src\n")

    assert found(repo, worktree=True) == ["mypy.ini: config loosened: mypy strict is off"]


def test_without_the_base_the_changes_are_those_since_head(repo: Path) -> None:
    changes = GitChanges(find_git()).changes(str(repo), "nope", worktree=True)

    assert changes is not None
    assert not changes.based


def test_outside_git_or_without_git_there_are_no_changes(repo: Path, tmp_path: Path) -> None:
    (tmp_path / "plain").mkdir()

    assert GitChanges(find_git()).changes(str(tmp_path / "plain"), "main", worktree=True) is None
    assert GitChanges(None).changes(str(repo), "main", worktree=True) is None


def test_the_stop_count_is_kept_per_session(repo: Path) -> None:
    history = GitHistory(find_git())

    assert history.stop_blocks(str(repo), "a") == 0
    assert history.set_stop_blocks(str(repo), "a", 2)
    assert history.set_stop_blocks(str(repo), "b", 1)

    assert (history.stop_blocks(str(repo), "a"), history.stop_blocks(str(repo), "b")) == (2, 1)
    assert not GitHistory(None).set_stop_blocks(str(repo), "a", 1)
    assert GitHistory(None).stop_blocks(str(repo), "a") == 0


def test_only_the_last_sessions_are_kept_and_one_that_repeats_counts_once(repo: Path) -> None:
    history = GitHistory(find_git())
    history.set_stop_blocks(str(repo), "first", 1)
    for count in range(_SESSIONS_KEPT + 1):
        history.set_stop_blocks(str(repo), "again", count)
    assert history.stop_blocks(str(repo), "first") == 1

    for n in range(_SESSIONS_KEPT - 1):
        history.set_stop_blocks(str(repo), f"s{n}", 1)

    assert history.stop_blocks(str(repo), "first") == 0
    assert history.stop_blocks(str(repo), "again") == _SESSIONS_KEPT


def test_a_damaged_line_in_the_stop_count_is_skipped(repo: Path) -> None:
    history = GitHistory(find_git())
    history.set_stop_blocks(str(repo), "a", 2)
    store = repo / ".git" / "work-flow" / "stop-blocks"
    store.write_text(f"b two\n{store.read_text()}")

    assert history.stop_blocks(str(repo), "a") == 2


def test_files_of_any_length_are_read_whole(repo: Path) -> None:
    for text in ("x = 1\n", "x = 10\n"):  # an even and an odd length
        (repo / "src" / "a.py").write_text(text, newline="\n")
        (repo / "src" / "b.py").write_text(IGNORE, newline="\n")
        commit(repo)

        changes = GitChanges(find_git()).changes(str(repo), "main", worktree=False)

        assert changes is not None
        assert changes.snapshot.after == {"src/a.py": text, "src/b.py": IGNORE}


def test_a_folder_with_a_config_files_name_is_not_read(repo: Path) -> None:
    (repo / "mypy.ini").mkdir()
    (repo / "mypy.ini" / "x").write_text("")
    (repo / "pyproject.toml").write_text(CONFIG + "# more\n")
    commit(repo)

    changes = GitChanges(find_git()).changes(str(repo), "main", worktree=False)

    assert changes is not None
    assert set(changes.snapshot.after) == {"pyproject.toml"}


@pytest.mark.skipif(os.name == "nt", reason="the stand-in for git is a shell script")
@pytest.mark.parametrize(
    "failure",
    ["*cat-file*) exit 3 ;;", "*cat-file*) kill -9 $$ ;;", '*--show-prefix*) rm "$0" ;;'],
    ids=["fails", "is killed", "is gone"],
)
def test_changes_that_git_cannot_read_are_not_taken_for_none(failure: str, repo: Path, tmp_path: Path) -> None:
    (repo / "src" / "a.py").write_text(CODE + IGNORE)
    broken = tmp_path / "git"
    broken.write_text(f'#!/bin/sh\ncase "$*" in\n{failure}\nesac\nexec git "$@"\n')
    broken.chmod(0o755)

    assert GitChanges(str(broken)).changes(str(repo), "main", worktree=True) is None


def test_a_byte_order_mark_does_not_hide_a_cast(repo: Path) -> None:
    (repo / "src" / "a.py").write_text("from typing import cast\nx = cast(int, 1)\n", encoding="utf-8-sig")

    assert found(repo, worktree=True) == ["src/a.py: cast added: x = cast(int, 1)"]
    commit(repo)
    assert found(repo, worktree=False) == ["src/a.py: cast added: x = cast(int, 1)"]


def test_a_new_config_in_a_subfolder_is_compared_with_the_root(repo: Path) -> None:
    (repo / "src" / "ruff.toml").write_text('[lint]\nselect = ["F"]\n')

    assert found(repo, worktree=True) == ["src/ruff.toml: config loosened: ruff select drops B"]


def test_without_the_base_the_upstream_is_used(repo: Path) -> None:
    git(repo, "branch", "-q", "--set-upstream-to=main")
    (repo / "src" / "a.py").write_text(CODE + IGNORE)
    commit(repo)

    assert len(found(repo, worktree=False, base="nope")) == 1


def type_guard(repo: Path, base: str = "main") -> int:
    return cli.run(["type-guard", "--root", str(repo), "--base", base], "1", wiring.build_context())


def test_type_guard_fails_until_the_reason_is_committed(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert type_guard(repo) == 0
    (repo / "src" / "a.py").write_text(CODE + IGNORE)
    commit(repo)
    assert type_guard(repo) == 1
    entry = capsys.readouterr().err.splitlines()[-1].strip()

    (repo / REASONS_PATH).parent.mkdir()
    (repo / REASONS_PATH).write_text(entry.replace("<the owner's reason>", "the stub is wrong") + "\n")
    assert type_guard(repo) == 1
    commit(repo)

    assert type_guard(repo) == 0
    assert type_guard(repo, "nope") == 2


@pytest.fixture
def with_tools(repo: Path) -> Path:
    """The repository with this environment's mypy and ruff in its .venv."""
    folder = repo / ".venv" / ("Scripts" if os.name == "nt" else "bin")
    folder.mkdir(parents=True)
    for tool in ("mypy", "ruff"):
        name = f"{tool}.exe" if os.name == "nt" else tool
        shutil.copy(Path(sys.executable).parent / name, folder / name)
    return repo


@pytest.fixture
def hook(monkeypatch: pytest.MonkeyPatch) -> Callable[[str, Path, str], int]:
    monkeypatch.delenv("VIRTUAL_ENV", raising=False)

    def run(name: str, repo: Path, event: str) -> int:
        env = {"CLAUDE_PROJECT_DIR": str(repo), "WORK_FLOW_BASE_BRANCH": "main"}
        context = replace(wiring.build_context(), env=env, read_stdin=lambda: event)
        return cli.run(["hook", name], "1", context)

    return run


def test_stop_blocks_on_a_type_error_until_it_is_fixed(
    with_tools: Path, hook: Callable[[str, Path, str], int], capsys: pytest.CaptureFixture[str]
) -> None:
    source = with_tools / "src" / "a.py"
    source.write_text(CODE + "y: str = f(1)\n")

    assert hook("stop-check", with_tools, "{}") == 2
    assert "src/a.py:3: error: Incompatible types" in capsys.readouterr().err.replace("\\", "/")
    # Another length: mypy takes a same-size edit within the same second for no change.
    source.write_text(CODE + "y: int = f(100)\n")
    assert hook("stop-check", with_tools, "{}") == 0
    assert capsys.readouterr().out == ""


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs folder permissions")
@pytest.mark.parametrize("line", ["y: str = f(1)", "y: str = f(1)  # type: ignore[assignment]"])
def test_a_store_that_cannot_be_written_does_not_loop(
    line: str, with_tools: Path, hook: Callable[[str, Path, str], int]
) -> None:
    (with_tools / "src" / "a.py").write_text(f"{CODE}{line}\n")
    store = with_tools / ".git" / "work-flow"
    store.mkdir(mode=0o555)

    assert hook("stop-check", with_tools, "{}") == 2
    assert hook("stop-check", with_tools, '{"stop_hook_active": true}') == 0


@pytest.mark.parametrize("setting", ["show_absolute_path", "show_error_end"])
def test_mypys_output_settings_do_not_hide_an_error(
    setting: str, with_tools: Path, hook: Callable[[str, Path, str], int]
) -> None:
    config = with_tools / "pyproject.toml"
    config.write_text(CONFIG.replace("strict = true", f"strict = true\n{setting} = true"))
    (with_tools / "src" / "a.py").write_text(CODE + "y: str = f(1)\n")

    assert hook("stop-check", with_tools, "{}") == 2


def test_post_edit_reports_ruff_findings_and_leaves_the_file_alone(
    with_tools: Path, hook: Callable[[str, Path, str], int], capsys: pytest.CaptureFixture[str]
) -> None:
    source = with_tools / "src" / "a.py"
    text = "import os\n\n\ndef f(x: list[int] = []) -> None: ...\n"
    source.write_text(text)
    event = f'{{"tool_input": {{"file_path": "{source.as_posix()}"}}}}'

    assert hook("post-edit", with_tools, event) == 2
    err = capsys.readouterr().err
    assert "B006" in err
    assert "F401" not in err  # the import's use may come with the next edit
    assert source.read_text() == text
    source.write_text(CODE)
    assert hook("post-edit", with_tools, event) == 0
    assert capsys.readouterr() == ("", "")


def test_tools_are_taken_from_the_project_then_the_active_environment(tmp_path: Path) -> None:
    active = tmp_path / "active" / "bin"
    active.mkdir(parents=True)
    script = active / "mypy"
    script.write_text("#!/bin/sh\necho active; exit 1\n")
    script.chmod(0o755)

    assert ProjectTools("posix", {}).mypy(str(tmp_path), (), 9) is None
    assert ProjectTools("nt", {}).ruff(str(tmp_path), (), 9) is None
    if os.name == "posix":
        run = ProjectTools("posix", {"VIRTUAL_ENV": str(active.parent)}).mypy(str(tmp_path), (), 9)
        assert run is not None
        assert (run.outcome, run.output, run.code) == (Outcome.FAILED, "active\n", 1)
        script.write_text("#!/nowhere/python\n")
        assert ProjectTools("posix", {"VIRTUAL_ENV": str(active.parent)}).mypy(str(tmp_path), (), 9) is None


@pytest.mark.skipif(os.name == "nt", reason="the stand-in for ruff is a shell script")
@pytest.mark.parametrize(
    ("os_name", "folder", "name"),
    [("nt", "Scripts", "ruff.exe"), ("posix", "bin", "ruff"), ("java", "bin", "ruff")],
)
def test_ruff_is_the_projects_or_else_the_one_on_path(os_name: str, folder: str, name: str, tmp_path: Path) -> None:
    def install(where: Path, says: str) -> None:
        where.mkdir(parents=True)
        (where / name).write_text(f"#!/bin/sh\necho {says}\n")
        (where / name).chmod(0o755)

    install(tmp_path / "path", "path")
    project = tmp_path / "project"
    project.mkdir()
    tools = ProjectTools(os_name, {"PATH": str(tmp_path / "path")})

    run = tools.ruff(str(project), (), 9)
    assert run is not None
    assert run.output == "path\n"
    install(project / ".venv" / folder, "project")
    run = tools.ruff(str(project), (), 9)
    assert run is not None
    assert run.output == "project\n"
