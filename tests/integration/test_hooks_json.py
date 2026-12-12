"""Run each hook in plugins/work-flow/hooks/hooks.json the way Claude Code runs it (TASK-10)."""

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.integration

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "work-flow"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]


type Hook = dict[str, object]


def hooks() -> dict[str, list[dict[str, Any]]]:
    document = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    table: dict[str, list[dict[str, Any]]] = document["hooks"]
    return table


def only_hook(event: str) -> Hook:
    [group] = hooks()[event]
    entries: list[Hook] = group["hooks"]
    [hook] = entries
    return hook


def run_hook(hook: Hook, payload: dict[str, object], project: Path) -> int:
    """Substitute the placeholders as Claude Code does, then run the command in bash."""
    assert hook["type"] == "command"
    assert hook["shell"] == "bash"
    command = str(hook["command"]).replace("${CLAUDE_PLUGIN_ROOT}", PLUGIN.as_posix())
    bash = shutil.which("bash")
    assert bash is not None
    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [bash, "-c", command],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project), "WORK_FLOW_BASE_BRANCH": "main"},
        check=False,
    )
    assert "Traceback" not in result.stderr, result.stderr
    return result.returncode


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_a.py").write_text("def test_a():\n    assert 1 == 1\n")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
        subprocess.run([*GIT, "-C", str(root), *args], check=True, capture_output=True)  # noqa: S603
    return root


def edit(repo: Path, new: str) -> dict[str, object]:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "tool_input": {
            "file_path": str(repo / "tests" / "test_a.py"),
            "old_string": "assert 1 == 1",
            "new_string": new,
        },
    }


def test_test_guard_runs_before_edits_to_files() -> None:
    [group] = hooks()["PreToolUse"]
    assert group["matcher"] == "Edit|Write|MultiEdit"


def test_test_guard_blocks_weakening_an_existing_test(repo: Path) -> None:
    assert run_hook(only_hook("PreToolUse"), edit(repo, "assert True"), repo) == 2


def test_test_guard_allows_adding_to_a_test(repo: Path) -> None:
    added = "assert 1 == 1\n    assert 2 == 2"
    assert run_hook(only_hook("PreToolUse"), edit(repo, added), repo) == 0


def test_stop_check_blocks_when_the_check_script_fails(repo: Path) -> None:
    (repo / "scripts").mkdir()
    (repo / "scripts" / "check.sh").write_text("echo broken; exit 1\n")

    assert run_hook(only_hook("Stop"), {"hook_event_name": "Stop"}, repo) == 2


def test_stop_check_allows_when_the_check_script_passes(repo: Path) -> None:
    (repo / "scripts").mkdir()
    (repo / "scripts" / "check.sh").write_text("exit 0\n")

    assert run_hook(only_hook("Stop"), {"hook_event_name": "Stop"}, repo) == 0


def test_stop_hook_waits_longer_than_the_check_timeout() -> None:
    hook = only_hook("Stop")
    assert isinstance(hook["timeout"], int)
    assert hook["timeout"] > 120  # the WORK_FLOW_STOP_TIMEOUT default in domain/stop_check.py
