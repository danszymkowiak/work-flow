import json
from dataclasses import replace
from pathlib import Path, PureWindowsPath

import pytest

from tests.fakes import FakeFilesystem
from work_flow.domain.decision_check import Branch
from work_flow.domain.stop_check import CheckRun, Outcome
from work_flow.domain.type_guard import Snapshot
from work_flow.entrypoints import cli
from work_flow.workflows.guard_tests import Diffs, Reasons
from work_flow.workflows.guard_types import Changes

WEAKENED = (
    "diff --git a/tests/test_a.py b/tests/test_a.py\n--- a/tests/test_a.py\n"
    "+++ b/tests/test_a.py\n@@ -1 +1 @@\n-    assert f() == 1\n"
)


class FakeHistory:
    def __init__(self, found: Diffs | None = None) -> None:
        self.found = found
        self.keys: frozenset[str] = frozenset()
        self.dirs: list[str] = []
        self.bases: list[str] = []
        self.blocks: dict[str, int] = {}

    def diffs(self, project_dir: str, base: str) -> Diffs | None:
        self.dirs.append(project_dir)
        self.bases.append(base)
        return self.found

    def reported(self, project_dir: str) -> frozenset[str]:
        return self.keys

    def record(self, project_dir: str, keys: frozenset[str]) -> None:
        self.keys |= keys

    def stop_blocks(self, project_dir: str, session: str) -> int:
        return self.blocks.get(session, 0)

    def set_stop_blocks(self, project_dir: str, session: str, count: int) -> bool:
        self.blocks[session] = count
        return True


class FixedBranch:
    def __init__(self, branch: Branch | None) -> None:
        self.result = branch

    def branch(self, root: str, base: str) -> Branch | None:
        return self.result


class NoScripts:
    def exists(self, path: str) -> bool:
        return False

    def run(self, script: str, cwd: str, timeout: int) -> CheckRun:
        raise AssertionError("no script to run")


class FixedChanges:
    def __init__(self, changes: Changes | None) -> None:
        self.result = changes

    def changes(self, project_dir: str, base: str, *, worktree: bool) -> Changes | None:
        return self.result


class FakeTools:
    """mypy and ruff that always give the same result, in a project that configures both."""

    def __init__(self, result: CheckRun | None = None) -> None:
        self.result = result
        self.args: list[tuple[str, ...]] = []

    def configs(self, folder: str) -> dict[str, str]:
        return {"pyproject.toml": '[tool.mypy]\nfiles = ["src"]\n[tool.ruff]\nline-length = 100\n'}

    def mypy(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        self.args.append(args)
        return self.result

    def ruff(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        self.args.append(args)
        return self.result


def make_context(
    files: dict[str, str],
    env: dict[str, str] | None = None,
    filesystem: FakeFilesystem | None = None,
    stdin: str = "",
    history: FakeHistory | None = None,
) -> cli.Context:
    def read_optional(path: Path) -> str | None:
        return files.get(path.as_posix())

    return cli.Context(
        env=env or {},
        home=Path("/home/u"),
        read_text=files.__getitem__,
        read_optional=read_optional,
        filesystem=filesystem or FakeFilesystem({}),
        plugin_root=Path("plugin"),
        read_stdin=lambda: stdin,
        history=history or FakeHistory(),
        branch_reader=FixedBranch(None),
        check_runner=NoScripts(),
        change_reader=FixedChanges(None),
        python_tools=FakeTools(),
    )


def test_no_arguments_succeeds() -> None:
    assert cli.run([], "1.2.3", make_context({})) == 0


def test_version_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.run(["--version"], "1.2.3", make_context({}))

    assert exit_info.value.code == 0
    assert "1.2.3" in capsys.readouterr().out


def test_denylist_defaults_to_home_file(capsys: pytest.CaptureFixture[str]) -> None:
    context = make_context({"/home/u/.work-flow-denylist": "acme\n", "a.py": "x = 'ACME'\n"})

    assert cli.run(["denylist-check", "a.py"], "1", context) == 1
    assert "a.py:1: denied term 'acme'" in capsys.readouterr().err


def test_denylist_env_overrides_path() -> None:
    context = make_context({"/etc/list": "beta\n", "a.py": "beta\n"}, env={"WORK_FLOW_DENYLIST": "/etc/list"})

    assert cli.run(["denylist-check", "a.py"], "1", context) == 1


def test_sync_reports_each_change(capsys: pytest.CaptureFixture[str]) -> None:
    fs = FakeFilesystem({"plugin": {"agents/a.md": b"a"}})

    assert cli.run(["sync", "--target", "repo"], "1", make_context({}, filesystem=fs)) == 0
    assert "create: .claude/agents/a.md" in capsys.readouterr().out
    assert fs.trees["repo"][".claude/agents/a.md"] == b"a"


def test_sync_dry_run_says_would_and_writes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    fs = FakeFilesystem({"plugin": {"agents/a.md": b"a"}})

    assert cli.run(["sync", "--target", "repo", "--dry-run"], "1", make_context({}, filesystem=fs)) == 0
    assert "would create: .claude/agents/a.md" in capsys.readouterr().out
    assert fs.applied == []


def test_sync_up_to_date(capsys: pytest.CaptureFixture[str]) -> None:
    fs = FakeFilesystem({"plugin": {}})

    assert cli.run(["sync", "--target", "repo"], "1", make_context({}, filesystem=fs)) == 0
    assert "up to date" in capsys.readouterr().out


def test_sync_conflict_exits_1(capsys: pytest.CaptureFixture[str]) -> None:
    fs = FakeFilesystem({"plugin": {"agents/a.md": b"a"}, "repo": {".claude/agents/a.md": b"b"}})

    assert cli.run(["sync", "--target", "repo"], "1", make_context({}, filesystem=fs)) == 1
    assert "conflict: .claude/agents/a.md" in capsys.readouterr().err


def test_sync_invalid_settings_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    fs = FakeFilesystem(
        {
            "plugin": {"hooks/hooks.json": b'{"hooks": {"Stop": []}}'},
            "repo": {".claude/settings.json": b"{"},
        }
    )

    assert cli.run(["sync", "--target", "repo"], "1", make_context({}, filesystem=fs)) == 2
    assert "error:" in capsys.readouterr().err


def push(command: object, cwd: str = "/repo") -> str:
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd})


def test_push_with_findings_asks_the_user(capsys: pytest.CaptureFixture[str]) -> None:
    history = FakeHistory(Diffs(log=WEAKENED, worktree=""))
    context = make_context({}, stdin=push("git push -u origin x"), history=history)

    assert cli.run(["hook", "push-guard"], "1", context) == 0

    decision = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "ask"
    assert "assert f() == 1" in decision["permissionDecisionReason"]
    assert history.dirs == ["/repo"]


@pytest.mark.parametrize("stdin", [push("ls"), push(None), "{not json", "[]", ""])
def test_push_guard_ignores_other_commands_and_bad_input(stdin: str, capsys: pytest.CaptureFixture[str]) -> None:
    history = FakeHistory(Diffs(log=WEAKENED, worktree=""))

    assert cli.run(["hook", "push-guard"], "1", make_context({}, stdin=stdin, history=history)) == 0
    assert capsys.readouterr().out == ""
    assert history.dirs == []


def test_push_with_nothing_found_says_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    context = make_context({}, stdin=push("git push"), history=FakeHistory(Diffs("", "")))

    assert cli.run(["hook", "push-guard"], "1", context) == 0
    assert capsys.readouterr().out == ""


def test_push_without_git_warns(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.run(["hook", "push-guard"], "1", make_context({}, stdin=push("git push"))) == 0
    assert "not checked" in capsys.readouterr().err


def test_stop_blocks_once_on_a_weakened_test_then_tells_the_user(
    capsys: pytest.CaptureFixture[str],
) -> None:
    history = FakeHistory(Diffs(log=None, worktree=WEAKENED))
    context = make_context({}, env={"CLAUDE_PROJECT_DIR": "/p"}, history=history)

    assert cli.run(["hook", "stop-check"], "1", context) == 2
    assert "assert f() == 1" in capsys.readouterr().err
    assert cli.run(["hook", "stop-check"], "1", context) == 0
    assert "assert f() == 1" in json.loads(capsys.readouterr().out)["systemMessage"]


def test_stop_right_after_a_blocked_stop_blocks_on_a_new_finding(
    capsys: pytest.CaptureFixture[str],
) -> None:
    history = FakeHistory(Diffs(log="", worktree=WEAKENED))
    stdin = '{"stop_hook_active": true}'
    context = make_context({}, env={"CLAUDE_PROJECT_DIR": "/p"}, stdin=stdin, history=history)

    assert cli.run(["hook", "stop-check"], "1", context) == 2
    assert "assert f() == 1" in capsys.readouterr().err


def test_stop_check_without_project_dir_is_skipped(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.run(["hook", "stop-check"], "1", make_context({})) == 0
    assert "CLAUDE_PROJECT_DIR is not set" in capsys.readouterr().err


def test_stop_check_warns_on_a_bad_timeout(capsys: pytest.CaptureFixture[str]) -> None:
    env = {"CLAUDE_PROJECT_DIR": "/p", "WORK_FLOW_STOP_TIMEOUT": "x"}

    assert cli.run(["hook", "stop-check"], "1", make_context({}, env=env)) == 0
    assert "WORK_FLOW_STOP_TIMEOUT" in capsys.readouterr().err


MEMORY = '[{"id": "m1", "text": "a|b", "source": "s", "created": "2026-01-01", "last_used": null, "hits": 9}]'


def test_backlog_lint_reports_a_task_in_progress_without_criteria(
    capsys: pytest.CaptureFixture[str],
) -> None:
    task = b"---\nid: TASK-4\nstatus: In Progress\n---\n"
    fs = FakeFilesystem({"repo": {"backlog/tasks/task-4.md": task}})

    assert cli.run(["backlog-lint", "--root", "repo"], "1", make_context({}, filesystem=fs)) == 1
    assert "TASK-4 is In Progress without acceptance criteria" in capsys.readouterr().err


def test_backlog_lint_passes_a_clean_backlog() -> None:
    fs = FakeFilesystem({"repo": {}})

    assert cli.run(["backlog-lint", "--root", "repo"], "1", make_context({}, filesystem=fs)) == 0


def test_decision_check_fails_without_a_reference(capsys: pytest.CaptureFixture[str]) -> None:
    branch = Branch(None, None, ("requirements.txt",), "bump")
    context = replace(make_context({}), branch_reader=FixedBranch(branch))

    assert cli.run(["decision-check", "--base", "origin/main"], "1", context) == 1
    assert "requirements.txt changed without a decision reference" in capsys.readouterr().err


def test_decision_check_passes_a_clean_branch() -> None:
    branch = Branch(None, None, ("src/a.py",), "x")
    context = replace(make_context({}), branch_reader=FixedBranch(branch))

    assert cli.run(["decision-check", "--base", "origin/main"], "1", context) == 0


def test_decision_check_without_a_base_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.run(["decision-check", "--base", "nope"], "1", make_context({})) == 2
    assert "cannot compare . with nope" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [["sync"], ["decision-check"]])
def test_a_missing_required_option_is_a_usage_error(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.run(argv, "1", make_context({}))

    assert exit_info.value.code == 2


def test_push_guard_compares_against_the_base_branch_from_the_environment() -> None:
    history = FakeHistory()
    stdin = json.dumps({"tool_input": {"command": "git push"}, "cwd": "/p"})
    env = {"WORK_FLOW_BASE_BRANCH": "origin/dev"}

    cli.run(["hook", "push-guard"], "1", make_context({}, env=env, stdin=stdin, history=history))

    assert history.bases == ["origin/dev"]


def test_stop_check_compares_against_the_base_branch_from_the_environment() -> None:
    history = FakeHistory()
    env = {"CLAUDE_PROJECT_DIR": "/p", "WORK_FLOW_BASE_BRANCH": "origin/dev"}

    cli.run(["hook", "stop-check"], "1", make_context({}, env=env, history=history))

    assert history.bases == ["origin/dev"]


def test_session_start_without_project_dir_is_silent(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.run(["hook", "session-start"], "1", make_context({})) == 0
    assert capsys.readouterr() == ("", "")


def test_session_start_warns_the_user_and_the_session(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    project = tmp_path.resolve().as_posix()
    files = {f"{project}/.claude/work-flow/lib/STAMP": "old\n"}
    filesystem = FakeFilesystem({"plugin/lib": {"work_flow/__init__.py": b""}})
    context = make_context(files, env={"CLAUDE_PROJECT_DIR": str(tmp_path)}, filesystem=filesystem)

    assert cli.run(["hook", "session-start"], "1", context) == 0

    output = json.loads(capsys.readouterr().out)
    assert "scaffold.py runtime" in output["systemMessage"]
    assert output["hookSpecificOutput"] == {
        "hookEventName": "SessionStart",
        "additionalContext": output["systemMessage"],
    }


def test_session_start_refresh_command_uses_forward_slashes_for_a_windows_plugin(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    files = {f"{tmp_path.resolve().as_posix()}/.claude/work-flow/lib/STAMP": "old\n"}
    filesystem = FakeFilesystem({"C:/plugins/work-flow/lib": {"work_flow/__init__.py": b""}})
    context = replace(
        make_context(files, env={"CLAUDE_PROJECT_DIR": str(tmp_path)}, filesystem=filesystem),
        plugin_root=PureWindowsPath(r"C:\plugins\work-flow"),
    )

    assert cli.run(["hook", "session-start"], "1", context) == 0

    warning = json.loads(capsys.readouterr().out)["systemMessage"]
    refresh = f" C:/plugins/work-flow/skills/setup/scaffold.py runtime {tmp_path.resolve().as_posix()}`"
    assert refresh in warning.replace("'", "")  # a Windows short name (RUNNER~1) is quoted


def check_failure(context: cli.Context, capsys: pytest.CaptureFixture[str]) -> str:
    assert cli.run(["hook", "session-start"], "1", context) == 0
    captured = capsys.readouterr()
    output = json.loads(captured.out)
    assert "hookSpecificOutput" not in output
    message: str = output["systemMessage"]
    assert message.startswith("work-flow: runtime not checked")
    return message


def test_session_start_with_an_unreadable_stamp_tells_the_user(capsys: pytest.CaptureFixture[str]) -> None:
    def unreadable(path: Path) -> str | None:
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")

    context = replace(make_context({}, env={"CLAUDE_PROJECT_DIR": "/p"}), read_optional=unreadable)

    assert "invalid start byte" in check_failure(context, capsys)


def test_session_start_with_an_unreadable_plugin_runtime_tells_the_user(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    project = tmp_path.resolve().as_posix()
    files = {f"{project}/.claude/work-flow/lib/STAMP": "old\n"}

    class Unreadable(FakeFilesystem):
        def read_tree(self, root: str, under: str) -> dict[str, bytes]:
            raise PermissionError(f"denied: {root}")

    context = make_context(files, env={"CLAUDE_PROJECT_DIR": str(tmp_path)}, filesystem=Unreadable({}))

    assert "denied: plugin/lib" in check_failure(context, capsys)


def test_session_start_with_no_plugin_runtime_tells_the_user(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    project = tmp_path.resolve().as_posix()
    files = {f"{project}/.claude/work-flow/lib/STAMP": "old\n"}
    context = make_context(files, env={"CLAUDE_PROJECT_DIR": str(tmp_path)})

    assert "no runtime at plugin/lib/work_flow" in check_failure(context, capsys)


IGNORED = Changes(Snapshot({}, {"src/a.py": "x = f()  # type: ignore[misc]\n"}), Reasons(), based=True)
CLEAN = Changes(Snapshot({}, {"src/a.py": "x = 1\n"}), Reasons(), based=True)
TYPE_ERROR = CheckRun(Outcome.FAILED, "src/a.py:1: error: bad  [misc]\n", 1)


def with_changes(changes: Changes | None, result: CheckRun | None = None, stdin: str = "") -> cli.Context:
    context = make_context({}, env={"CLAUDE_PROJECT_DIR": "/p"}, stdin=stdin, history=FakeHistory(Diffs("", "")))
    return replace(context, change_reader=FixedChanges(changes), python_tools=FakeTools(result))


@pytest.mark.parametrize(
    ("changes", "code", "said"),
    [(CLEAN, 0, ""), (IGNORED, 1, "ignore added"), (None, 2, "cannot compare . with main")],
)
def test_type_guard_exit_codes(
    changes: Changes | None, code: int, said: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.run(["type-guard", "--base", "main"], "1", with_changes(changes)) == code
    assert said in capsys.readouterr().err


def test_push_with_a_new_ignore_asks_the_user(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.run(["hook", "push-guard"], "1", with_changes(IGNORED, stdin=push("git push"))) == 0

    decision = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert "type: ignore[misc]" in decision["permissionDecisionReason"]


def test_stop_blocks_once_on_a_new_ignore(capsys: pytest.CaptureFixture[str]) -> None:
    context = with_changes(IGNORED)

    assert cli.run(["hook", "stop-check"], "1", context) == 2
    assert "type: ignore[misc]" in capsys.readouterr().err
    assert cli.run(["hook", "stop-check"], "1", context) == 0


def test_stop_blocks_on_a_type_error_three_times_in_a_row_then_tells_the_user(
    capsys: pytest.CaptureFixture[str],
) -> None:
    context = with_changes(CLEAN, TYPE_ERROR, stdin='{"session_id": "s"}')
    again = replace(context, read_stdin=lambda: '{"session_id": "s", "stop_hook_active": true}')

    codes = [cli.run(["hook", "stop-check"], "1", c) for c in (context, again, again)]

    assert codes == [2, 2, 2]
    assert "src/a.py:1: error: bad" in capsys.readouterr().err
    assert cli.run(["hook", "stop-check"], "1", again) == 0
    assert "still failing after repeated tries" in json.loads(capsys.readouterr().out)["systemMessage"]
    assert cli.run(["hook", "stop-check"], "1", context) == 2  # the next turn starts at zero


def edit(path: str) -> str:
    return json.dumps({"tool_name": "Edit", "tool_input": {"file_path": path}})


def post_edit(tmp_path: Path, stdin: str, result: CheckRun | None) -> tuple[int, FakeTools]:
    tools = FakeTools(result)
    context = make_context({}, env={"CLAUDE_PROJECT_DIR": str(tmp_path)}, stdin=stdin)
    return cli.run(["hook", "post-edit"], "1", replace(context, python_tools=tools)), tools


def test_post_edit_shows_ruffs_findings_to_claude(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    result = CheckRun(Outcome.FAILED, "src/a.py:1:1: B006", 1)

    code, tools = post_edit(tmp_path, edit(str(tmp_path / "src" / "a.py")), result)

    assert code == 2
    assert "B006" in capsys.readouterr().err
    assert tools.args[0][-2:] == ("--", "src/a.py")


def test_post_edit_tells_the_user_when_ruff_cannot_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _ = post_edit(tmp_path, edit(str(tmp_path / "a.py")), CheckRun(Outcome.FAILED, "bad config", 2))

    assert code == 0
    assert "bad config" in json.loads(capsys.readouterr().out)["systemMessage"]


@pytest.mark.parametrize("stdin", ["", '{"tool_input": {}}', '{"tool_input": 1}', edit("/elsewhere/a.py")])
def test_post_edit_ignores_other_files_and_bad_input(
    stdin: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, tools = post_edit(tmp_path, stdin, CheckRun(Outcome.FAILED, "x", 1))

    assert (code, tools.args) == (0, [])
    assert capsys.readouterr() == ("", "")


def test_post_edit_without_project_dir_is_silent(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.run(["hook", "post-edit"], "1", make_context({}, stdin=edit("a.py"))) == 0
    assert capsys.readouterr() == ("", "")


def test_a_handoff_defers_the_test_guard_without_using_up_its_finding(capsys: pytest.CaptureFixture[str]) -> None:
    history = FakeHistory(Diffs(log=None, worktree=WEAKENED))
    context = make_context({}, env={"CLAUDE_PROJECT_DIR": "/p"}, history=history)
    handed_off = replace(context, handoff_age=lambda _project_dir: 60.0)

    assert cli.run(["hook", "stop-check"], "1", handed_off) == 0
    assert "skipped" in json.loads(capsys.readouterr().out)["systemMessage"]
    assert history.keys == frozenset()
    assert cli.run(["hook", "stop-check"], "1", context) == 2
    assert "assert f() == 1" in capsys.readouterr().err


def test_a_handoff_runs_no_type_check_and_uses_up_no_finding_and_no_stop_block(
    capsys: pytest.CaptureFixture[str],
) -> None:
    history, tools = FakeHistory(Diffs("", "")), FakeTools(TYPE_ERROR)
    stdin = '{"session_id": "s"}'
    context = make_context({}, env={"CLAUDE_PROJECT_DIR": "/p"}, stdin=stdin, history=history)
    context = replace(context, change_reader=FixedChanges(IGNORED), python_tools=tools)
    handed_off = replace(context, handoff_age=lambda _project_dir: 60.0)

    assert cli.run(["hook", "stop-check"], "1", handed_off) == 0
    assert (tools.args, history.keys, history.blocks) == ([], frozenset(), {})

    assert cli.run(["hook", "stop-check"], "1", context) == 2
    assert "src/a.py:1: error: bad" in capsys.readouterr().err
    tools.result = CheckRun(Outcome.PASSED, "", 0)
    assert cli.run(["hook", "stop-check"], "1", context) == 2
    assert "type: ignore[misc]" in capsys.readouterr().err


def test_a_handoff_leaves_the_push_guard_on(capsys: pytest.CaptureFixture[str]) -> None:
    history = FakeHistory(Diffs(log=WEAKENED, worktree=""))
    context = make_context({}, stdin=push("git push"), history=history)

    assert cli.run(["hook", "push-guard"], "1", replace(context, handoff_age=lambda _project_dir: 60.0)) == 0
    decision = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "ask"


def test_a_handoff_leaves_the_type_guard_on_at_push(capsys: pytest.CaptureFixture[str]) -> None:
    context = replace(with_changes(IGNORED, stdin=push("git push")), handoff_age=lambda _project_dir: 60.0)

    assert cli.run(["hook", "push-guard"], "1", context) == 0
    decision = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert "type: ignore[misc]" in decision["permissionDecisionReason"]
