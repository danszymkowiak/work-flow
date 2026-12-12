from dataclasses import replace
from pathlib import Path

import pytest

from work_flow import bootstrap
from work_flow.entrypoints import cli

pytestmark = pytest.mark.integration


def project(tmp_path: Path, script: str | None) -> Path:
    if script is not None:
        (tmp_path / "scripts").mkdir()
        (tmp_path / "scripts/check.sh").write_text(script)
    return tmp_path


def run_hook(project_dir: Path, timeout: str = "10") -> int:
    context = replace(
        bootstrap.build_context(),
        env={"CLAUDE_PROJECT_DIR": str(project_dir), "WORK_FLOW_STOP_TIMEOUT": timeout},
        read_stdin=lambda: '{"hook_event_name": "Stop", "stop_hook_active": false}',
    )
    return cli.run(["hook", "stop-check"], "test", context)


def test_passing_check_allows(tmp_path: Path) -> None:
    assert run_hook(project(tmp_path, '[ "$1" = --fast ] && exit 0; exit 1\n')) == 0


def test_failing_check_blocks_with_the_last_60_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = 'for i in $(seq 1 100); do echo "out $i"; done; echo "err" >&2; exit 1\n'

    assert run_hook(project(tmp_path, script)) == 2

    err = capsys.readouterr().err
    assert "out 100" in err
    assert "err" in err
    assert "out 42\n" in err
    assert "out 41\n" not in err


def test_missing_script_allows_with_a_note(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_hook(project(tmp_path, None)) == 0
    assert "no scripts/check.sh" in capsys.readouterr().err


def test_timeout_allows_with_a_note(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_hook(project(tmp_path, "sleep 30 & sleep 30\n"), timeout="1") == 0
    assert "timed out after 1 s" in capsys.readouterr().err
