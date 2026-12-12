import json
import os
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from work_flow import bootstrap
from work_flow.entrypoints import cli

pytestmark = pytest.mark.integration


GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]


def git(repo: Path, *args: str) -> None:
    subprocess.run([*GIT, "-C", str(repo), *args], check=True, capture_output=True)  # noqa: S603


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests/test_a.py").write_text("def test_a():\n    assert 1 == 1\n")
    (root / "src").mkdir()
    (root / "src/a.py").write_text("x = 1\n")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    return root


def run_hook(event: dict[str, object], base: str = "main") -> int:
    context = replace(
        bootstrap.build_context(),
        env={"WORK_FLOW_BASE_BRANCH": base},
        read_stdin=lambda: json.dumps(event),
    )
    return cli.run(["hook", "test-guard"], "test", context)


def edit_event(path: Path, old: str, new: str) -> dict[str, object]:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "tool_input": {"file_path": str(path), "old_string": old, "new_string": new},
    }


def test_new_test_file_is_allowed(repo: Path) -> None:
    event: dict[str, object] = {
        "tool_name": "Write",
        "tool_input": {"file_path": str(repo / "tests/test_new.py"), "content": "x"},
    }

    assert run_hook(event) == 0


def test_editing_a_test_on_base_is_blocked_with_exit_2(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    event = edit_event(repo / "tests/test_a.py", "assert 1 == 1", "assert True")

    assert run_hook(event) == 2
    assert ".work-flow/allow-test-edits" in capsys.readouterr().err


def test_adding_a_test_to_a_file_on_base_is_allowed(repo: Path) -> None:
    old = "    assert 1 == 1\n"
    event = edit_event(repo / "tests/test_a.py", old, old + "\n\ndef test_b():\n    pass\n")

    assert run_hook(event) == 0


def test_override_file_allows(repo: Path) -> None:
    (repo / ".work-flow").mkdir()
    (repo / ".work-flow/allow-test-edits").touch()
    event = edit_event(repo / "tests/test_a.py", "assert 1 == 1", "assert True")

    assert run_hook(event) == 0


def test_non_test_file_is_allowed(repo: Path) -> None:
    assert run_hook(edit_event(repo / "src/a.py", "x = 1", "x = 2")) == 0


def test_no_git_repository_allows_with_a_warning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "plain/tests/test_a.py"
    path.parent.mkdir(parents=True)
    path.write_text("x\n")

    assert run_hook(edit_event(path, "x", "y")) == 0
    assert "cannot check" in capsys.readouterr().err


def test_missing_base_branch_allows_with_a_warning(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    event = edit_event(repo / "tests/test_a.py", "assert 1 == 1", "assert True")

    assert run_hook(event, base="origin/nope") == 0
    assert "cannot check" in capsys.readouterr().err


def test_hook_command_runs_from_the_shell(repo: Path) -> None:
    event = edit_event(repo / "tests/test_a.py", "assert 1 == 1", "assert True")
    uv = shutil.which("uv")
    assert uv is not None

    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [uv, "run", "work-flow", "hook", "test-guard"],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env={**os.environ, "WORK_FLOW_BASE_BRANCH": "main"},
        cwd=Path(__file__).resolve().parents[2],
        check=False,
    )

    assert result.returncode == 2, result.stderr
