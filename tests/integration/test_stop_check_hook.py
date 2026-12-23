import json
import os
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from work_flow import wiring
from work_flow.domain.stop_check import HANDOFF_LIMIT, Outcome
from work_flow.entrypoints import cli
from work_flow.io.git import HANDOFF
from work_flow.io.process import ProcessRunner

pytestmark = pytest.mark.integration


def project(tmp_path: Path, script: str | None) -> Path:
    if script is not None:
        (tmp_path / "scripts").mkdir()
        (tmp_path / "scripts/check.sh").write_text(script)
    return tmp_path


def run_hook(project_dir: Path, timeout: str = "10") -> int:
    context = replace(
        wiring.build_context(),
        env={"CLAUDE_PROJECT_DIR": str(project_dir), "WORK_FLOW_STOP_TIMEOUT": timeout},
        read_stdin=lambda: '{"hook_event_name": "Stop", "stop_hook_active": false}',
    )
    return cli.run(["hook", "stop-check"], "test", context)


def test_passing_check_allows(tmp_path: Path) -> None:
    assert run_hook(project(tmp_path, '[ "$1" = --fast ] && exit 0; exit 1\n')) == 0


def test_failing_check_blocks_with_the_last_60_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    script = 'for i in $(seq 1 100); do echo "out $i"; done; echo "err" >&2; exit 1\n'

    assert run_hook(project(tmp_path, script)) == 2

    err = capsys.readouterr().err
    assert "out 100" in err
    assert "err" in err
    assert "out 42\n" in err
    assert "out 41\n" not in err


def test_missing_script_allows_and_says_nothing_about_it(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_hook(project(tmp_path, None)) == 0
    assert "check.sh" not in capsys.readouterr().err


def test_timeout_allows_with_a_note(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_hook(project(tmp_path, "sleep 30 & sleep 30\n"), timeout="1") == 0
    assert "timed out after 1 s" in capsys.readouterr().err


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
def test_script_killed_by_a_signal_fails(tmp_path: Path) -> None:
    script = project(tmp_path, "kill -9 $$\n") / "scripts" / "check.sh"

    run = ProcessRunner().run(str(script), str(tmp_path), 10)

    assert run.outcome is Outcome.FAILED


@pytest.fixture
def red_repo(tmp_path: Path) -> Path:
    """A git repository whose fast checks fail."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)  # noqa: S603, S607
    return project(tmp_path, "echo half-finished; exit 1\n")


def hand_off(git_dir: Path, age: float = 0) -> Path:
    marker = git_dir / HANDOFF
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()
    written = marker.stat().st_mtime - age
    os.utime(marker, (written, written))
    return marker


def test_a_handoff_skips_the_check_and_says_so_until_the_marker_is_removed(
    red_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    marker = hand_off(red_repo / ".git")

    assert run_hook(red_repo) == 0
    assert "skipped" in json.loads(capsys.readouterr().out)["systemMessage"]

    marker.unlink()
    assert run_hook(red_repo) == 2
    assert "half-finished" in capsys.readouterr().err


def test_a_forgotten_handoff_marker_expires(red_repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    hand_off(red_repo / ".git", age=HANDOFF_LIMIT + 1)

    assert run_hook(red_repo) == 2
    assert "half-finished" in capsys.readouterr().err


def test_without_git_there_is_no_handoff(tmp_path: Path) -> None:
    assert run_hook(project(tmp_path, "exit 1\n")) == 2


def test_a_handoff_in_a_linked_worktree_leaves_the_main_checkout_gated(red_repo: Path, tmp_path: Path) -> None:
    git = ["git", "-C", str(red_repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run([*git, "add", "scripts"], check=True)  # noqa: S603
    subprocess.run([*git, "commit", "-q", "-m", "base"], check=True)  # noqa: S603
    linked = tmp_path / "linked"
    subprocess.run([*git, "worktree", "add", "-q", str(linked)], check=True)  # noqa: S603
    assert (linked / ".git").is_file()
    git_dir = subprocess.run(  # noqa: S603
        ["git", "-C", str(linked), "rev-parse", "--absolute-git-dir"],  # noqa: S607
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    hand_off(Path(git_dir))

    assert run_hook(linked) == 0
    assert run_hook(red_repo) == 2
