"""The plugin runs the vendored copy of work_flow with nothing installed (TASK-4)."""

import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import work_flow

pytestmark = pytest.mark.integration

REPO = Path(__file__).resolve().parents[2]
PLUGIN = REPO / "plugins" / "work-flow"


@pytest.fixture
def installed_plugin(tmp_path: Path) -> Path:
    """A copy of the plugin folder away from the checkout, as an install would place it."""
    target = tmp_path / "installed" / "work-flow"
    shutil.copytree(PLUGIN, target, ignore=shutil.ignore_patterns("__pycache__"))
    return target


def run_plain(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run with -S: no site-packages, so only the standard library and the vendored copy load."""
    return subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, "-S", str(script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_package_version_matches_pyproject() -> None:
    project = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert work_flow.__version__ == project["version"]


def test_launcher_prints_the_version_without_site_packages(installed_plugin: Path) -> None:
    result = run_plain(installed_plugin / "scripts" / "work-flow.py", "--version")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"work-flow {work_flow.__version__}"


def test_launcher_syncs_its_own_plugin_folder_by_default(
    installed_plugin: Path, tmp_path: Path
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()

    result = run_plain(installed_plugin / "scripts" / "work-flow.py", "sync", "--target", str(repo))

    assert result.returncode == 0, result.stderr
    assert (repo / ".claude" / "skills" / "write-task" / "SKILL.md").is_file()
    assert (repo / ".claude" / "work-flow" / "lib" / "work_flow" / "wiring.py").is_file()
    synced_launcher = repo / ".claude" / "work-flow" / "scripts" / "work-flow.py"
    assert run_plain(synced_launcher, "--version").returncode == 0


def test_checkout_defaults_to_the_repository_plugin_folder(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()

    result = run_plain(
        PLUGIN / "scripts" / "work-flow.py", "sync", "--target", str(repo), "--dry-run"
    )

    assert result.returncode == 0, result.stderr
    assert "would create: .claude/skills/write-task/SKILL.md" in result.stdout


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash (Git Bash on Windows)")
def test_bash_launcher_finds_a_python_and_runs_the_plugin(installed_plugin: Path) -> None:
    bash = shutil.which("bash")
    assert bash is not None
    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [bash, str(installed_plugin / "scripts" / "work-flow"), "--version"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"work-flow {work_flow.__version__}"


def run_source(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run this checkout's ``wiring.main`` with real command-line arguments."""
    return subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, "-c", "from work_flow.wiring import main; main()", *args],
        capture_output=True,
        text=True,
        check=False,
        env=env,
        stdin=subprocess.DEVNULL,
    )


def test_main_runs_the_command_named_on_the_command_line(tmp_path: Path) -> None:
    result = run_source("sync", "--target", str(tmp_path), "--plugin", str(PLUGIN), "--dry-run")

    assert result.returncode == 0, result.stderr
    assert "would create: .claude/skills/write-task/SKILL.md" in result.stdout


def test_main_runs_a_hook_named_on_the_command_line() -> None:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}

    result = run_source("hook", "stop-check", env=env)

    assert result.returncode == 0, result.stderr
    assert "CLAUDE_PROJECT_DIR is not set" in result.stderr


def test_a_copy_under_lib_finds_the_plugin_folder_above_it(tmp_path: Path) -> None:
    plugin = tmp_path / "plugin"
    shutil.copytree(
        REPO / "src" / "work_flow",
        plugin / "lib" / "work_flow",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    code = (
        f"import sys; sys.path.insert(0, {str(plugin / 'lib')!r}); "
        "from work_flow import wiring; print(wiring.PLUGIN_ROOT)"
    )

    # -S, so the checkout's installed package does not shadow the copy.
    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, "-S", "-c", code], capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stderr
    assert Path(result.stdout.strip()) == plugin.resolve()
