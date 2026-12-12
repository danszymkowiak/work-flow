from datetime import date
from pathlib import Path

import pytest

from tests.fakes import FakeFilesystem
from work_flow.application.memory_report import CommandFailedError
from work_flow.domain.stop_check import CheckRun
from work_flow.entrypoints import cli


class NoRepository:
    def real_path(self, path: str) -> str:
        return path

    def root_of(self, path: str) -> str | None:
        return None

    def exists_on_base(self, root: str, base: str, path: str) -> bool | None:
        return None

    def read_current(self, path: str) -> str | None:
        return None

    def exists(self, path: str) -> bool:
        return False


class NoScripts:
    def exists(self, path: str) -> bool:
        return False

    def run(self, script: str, cwd: str, timeout: int) -> CheckRun:
        raise AssertionError("no script to run")


def make_context(
    files: dict[str, str],
    env: dict[str, str] | None = None,
    filesystem: FakeFilesystem | None = None,
    stdin: str = "",
    commands: dict[str, str] | None = None,
) -> cli.Context:
    known = commands or {}

    def run_command(command: str) -> str:
        if command not in known:
            raise CommandFailedError(f"{command}: not found")
        return known[command]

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
        repository=NoRepository(),
        check_runner=NoScripts(),
        run_command=run_command,
        today=lambda: date(2026, 12, 12),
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
    context = make_context(
        {"/etc/list": "beta\n", "a.py": "beta\n"}, env={"WORK_FLOW_DENYLIST": "/etc/list"}
    )

    assert cli.run(["denylist-check", "a.py"], "1", context) == 1


def test_sync_reports_each_change(capsys: pytest.CaptureFixture[str]) -> None:
    fs = FakeFilesystem({"plugin": {"agents/a.md": b"a"}})

    assert cli.run(["sync", "--target", "repo"], "1", make_context({}, filesystem=fs)) == 0
    assert "create: .claude/agents/a.md" in capsys.readouterr().out
    assert fs.trees["repo"][".claude/agents/a.md"] == b"a"


def test_sync_dry_run_says_would_and_writes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    fs = FakeFilesystem({"plugin": {"agents/a.md": b"a"}})

    assert (
        cli.run(["sync", "--target", "repo", "--dry-run"], "1", make_context({}, filesystem=fs))
        == 0
    )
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


@pytest.mark.parametrize(
    ("stdin", "warning"),
    [("{not json", "not JSON"), ("[]", "no tool_input"), ('{"tool_input": 1}', "no tool_input")],
)
def test_test_guard_allows_unreadable_input_with_a_warning(
    stdin: str, warning: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.run(["hook", "test-guard"], "1", make_context({}, stdin=stdin)) == 0
    assert warning in capsys.readouterr().err


def test_test_guard_without_a_repository_warns_for_test_files(
    capsys: pytest.CaptureFixture[str],
) -> None:
    event = '{"tool_name": "Edit", "tool_input": {"file_path": "/x/tests/t.py"}}'

    assert cli.run(["hook", "test-guard"], "1", make_context({}, stdin=event)) == 0
    assert "cannot check" in capsys.readouterr().err


def test_stop_check_without_project_dir_is_skipped(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.run(["hook", "stop-check"], "1", make_context({})) == 0
    assert "CLAUDE_PROJECT_DIR is not set" in capsys.readouterr().err


def test_stop_check_warns_on_a_bad_timeout(capsys: pytest.CaptureFixture[str]) -> None:
    env = {"CLAUDE_PROJECT_DIR": "/p", "WORK_FLOW_STOP_TIMEOUT": "x"}

    assert cli.run(["hook", "stop-check"], "1", make_context({}, env=env)) == 0
    err = capsys.readouterr().err
    assert "WORK_FLOW_STOP_TIMEOUT" in err
    assert "no scripts/check.sh" in err


MEMORY = (
    '[{"id": "m1", "text": "a|b", "source": "s", "created": "2026-01-01",'
    ' "last_used": null, "hits": 9}]'
)


def test_memory_report_prints_a_table(capsys: pytest.CaptureFixture[str]) -> None:
    context = make_context({}, env={"WORK_FLOW_MEMORY_CMD": "mem"}, commands={"mem": MEMORY})

    assert cli.run(["memory-report"], "1", context) == 0
    out = capsys.readouterr().out
    assert "| m1 | promote |" in out
    assert "a\\|b" in out


def test_memory_report_without_command_prints_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        cli.run(["memory-report"], "1", make_context({}, env={"WORK_FLOW_PROMOTE_HITS": "x"})) == 0
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "WORK_FLOW_PROMOTE_HITS" in captured.err


def test_memory_report_fails_loudly_on_bad_output(capsys: pytest.CaptureFixture[str]) -> None:
    context = make_context({}, env={"WORK_FLOW_MEMORY_CMD": "mem"}, commands={"mem": "oops"})

    assert cli.run(["memory-report"], "1", context) == 2
    assert "not valid JSON" in capsys.readouterr().err


def test_memory_report_fails_loudly_when_the_command_fails(
    capsys: pytest.CaptureFixture[str],
) -> None:
    context = make_context({}, env={"WORK_FLOW_MEMORY_CMD": "missing"})

    assert cli.run(["memory-report"], "1", context) == 2
    assert "error:" in capsys.readouterr().err
