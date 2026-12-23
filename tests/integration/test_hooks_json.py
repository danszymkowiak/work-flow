"""Run each hook in plugins/work-flow/hooks/hooks.json the way Claude Code runs it (TASK-10, 38)."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NotRequired, TypedDict

import pytest

from work_flow.domain.runtime_stamp import STAMP_PATH
from work_flow.domain.test_guard import REASONS_PATH, Finding, Kind

pytestmark = pytest.mark.integration

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "work-flow"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]


type Hook = dict[str, object]


class HookGroup(TypedDict):
    matcher: NotRequired[str]
    hooks: list[Hook]


def hooks() -> dict[str, list[HookGroup]]:
    document = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    table: dict[str, list[HookGroup]] = document["hooks"]
    return table


def only_hook(event: str) -> Hook:
    [group] = hooks()[event]
    [hook] = group["hooks"]
    return hook


def run_hook(hook: Hook, payload: dict[str, object], project: Path) -> subprocess.CompletedProcess[str]:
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
    return result


def git(repo: Path, *args: str) -> None:
    subprocess.run([*GIT, "-C", str(repo), *args], check=True, capture_output=True)  # noqa: S603


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_a.py").write_text("def test_a():\n    assert 1 == 1\n")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
        git(root, *args)
    git(root, "switch", "-q", "-c", "work")
    return root


def push(repo: Path) -> dict[str, object]:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "git push"},
        "cwd": str(repo),
    }


def test_push_guard_runs_before_shell_commands() -> None:
    [group] = hooks()["PreToolUse"]
    assert group["matcher"] == "Bash|PowerShell"


def test_push_guard_asks_before_pushing_a_weakened_test(repo: Path) -> None:
    (repo / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n")
    git(repo, "commit", "-q", "-am", "weaken")

    result = run_hook(only_hook("PreToolUse"), push(repo), repo)

    assert result.returncode == 0
    decision = json.loads(result.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "ask"
    assert "assert 1 == 1" in decision["permissionDecisionReason"]


def test_push_guard_is_silent_when_a_test_is_added(repo: Path) -> None:
    with (repo / "tests" / "test_a.py").open("a") as file:
        file.write("\n\ndef test_b():\n    assert 2 == 2\n")
    git(repo, "commit", "-q", "-am", "add")

    result = run_hook(only_hook("PreToolUse"), push(repo), repo)

    assert (result.returncode, result.stdout) == (0, "")


def test_stop_check_blocks_when_the_check_script_fails(repo: Path) -> None:
    (repo / "scripts").mkdir()
    (repo / "scripts" / "check.sh").write_text("echo broken; exit 1\n")

    assert run_hook(only_hook("Stop"), {"hook_event_name": "Stop"}, repo).returncode == 2


def test_stop_check_allows_when_the_check_script_passes(repo: Path) -> None:
    (repo / "scripts").mkdir()
    (repo / "scripts" / "check.sh").write_text("exit 0\n")

    assert run_hook(only_hook("Stop"), {"hook_event_name": "Stop"}, repo).returncode == 0


def test_stop_check_allows_a_weakened_test_with_a_reason_and_blocks_without_it(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    (repo / "scripts").mkdir()
    (repo / "scripts" / "check.sh").write_text("exit 0\n")
    (repo / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n")
    key = Finding("tests/test_a.py", Kind.REMOVED, "assert 1 == 1").key
    reasons = repo / REASONS_PATH
    reasons.parent.mkdir()
    reasons.write_text(f"{key} the task replaced this check\n")
    stop: dict[str, object] = {"hook_event_name": "Stop"}

    explained = run_hook(only_hook("Stop"), stop, repo)
    reasons.write_text("")
    unexplained = run_hook(only_hook("Stop"), stop, repo)

    assert explained.returncode == 0
    assert "the task replaced this check" in explained.stdout
    assert unexplained.returncode == 2
    assert f"{key} " in unexplained.stderr


def test_stop_hook_waits_longer_than_the_check_timeout() -> None:
    hook = only_hook("Stop")
    assert isinstance(hook["timeout"], int)
    assert hook["timeout"] > 120  # the WORK_FLOW_STOP_TIMEOUT default in domain/stop_check.py


def scaffold(plugin: Path, project: Path) -> Path:
    """Set up ``project`` with ``plugin``'s setup skill, vendoring that plugin's runtime."""
    args = ["--project", "p", "--description", "P.", "--author", "A", "--email", "a@x.invalid", "--ci", "none"]
    subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, str(plugin / "skills" / "setup" / "scaffold.py"), "files", str(project), *args],
        check=True,
        capture_output=True,
    )
    return project


def session_start(project: Path) -> subprocess.CompletedProcess[str]:
    return run_hook(only_hook("SessionStart"), {"hook_event_name": "SessionStart", "source": "startup"}, project)


def test_session_start_warns_when_the_project_vendored_a_different_runtime(tmp_path: Path) -> None:
    older = tmp_path / "older-plugin"
    shutil.copytree(PLUGIN, older, ignore=shutil.ignore_patterns("__pycache__"))
    with (older / "lib" / "work_flow" / "__init__.py").open("a") as file:
        file.write("# an older release\n")
    project = scaffold(older, tmp_path / "project")

    result = session_start(project)

    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert older.as_posix() not in output["systemMessage"]  # the refresh runs the installed plugin
    refresh = f"{PLUGIN.as_posix()}/skills/setup/scaffold.py runtime {project.resolve().as_posix()}`"
    assert refresh in output["systemMessage"].replace("'", "")  # a Windows short name (RUNNER~1) is quoted
    context = output["hookSpecificOutput"]
    assert context["hookEventName"] == "SessionStart"
    assert context["additionalContext"] == output["systemMessage"]


def test_session_start_warns_when_the_projects_copy_was_edited_and_is_silent_after_the_refresh(
    tmp_path: Path,
) -> None:
    project = scaffold(PLUGIN, tmp_path / "project")
    with (project / ".claude" / "work-flow" / "lib" / "work_flow" / "wiring.py").open("a") as file:
        file.write("# edited by hand\n")

    edited = session_start(project)
    subprocess.run(  # noqa: S603 - the refresh the warning names, with this Python
        [sys.executable, str(PLUGIN / "skills" / "setup" / "scaffold.py"), "runtime", str(project)],
        check=True,
        capture_output=True,
    )
    refreshed = session_start(project)

    assert edited.returncode == 0
    assert "scaffold.py runtime" in json.loads(edited.stdout)["systemMessage"]
    assert (refreshed.returncode, refreshed.stdout) == (0, "")


def test_session_start_is_silent_when_the_project_vendored_this_runtime(tmp_path: Path) -> None:
    project = scaffold(PLUGIN, tmp_path / "project")
    assert (project / STAMP_PATH).is_file()

    result = session_start(project)

    assert (result.returncode, result.stdout) == (0, "")


def test_session_start_is_silent_in_a_project_that_vendors_nothing(repo: Path) -> None:
    result = session_start(repo)

    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_post_edit_hook_runs_after_edits_and_is_silent_without_python(repo: Path) -> None:
    [group] = hooks()["PostToolUse"]
    assert group["matcher"] == "Edit|Write"
    event: dict[str, object] = {"tool_name": "Edit", "tool_input": {"file_path": str(repo / "README.md")}}

    result = run_hook(only_hook("PostToolUse"), event, repo)

    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
