import json
from pathlib import Path

import pytest

from work_flow import bootstrap
from work_flow.entrypoints import cli

pytestmark = pytest.mark.integration

HOOKS = {
    "hooks": {
        "Stop": [{"hooks": [{"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/scripts/s"}]}]
    }
}


@pytest.fixture
def plugin(tmp_path: Path) -> Path:
    root = tmp_path / "plugin"
    files = {
        ".claude-plugin/plugin.json": '{"name": "work-flow"}',
        "skills/groom/SKILL.md": "groom",
        "agents/reviewer.md": "reviewer",
        "scripts/s": "echo",
        "hooks/hooks.json": json.dumps(HOOKS),
    }
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    return root


def sync(plugin: Path, repo: Path, *extra: str) -> int:
    return cli.run(
        ["sync", "--target", str(repo), "--plugin", str(plugin), *extra],
        "test",
        bootstrap.build_context(),
    )


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_fresh_repo_gets_skills_agents_scripts_and_hooks(plugin: Path, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()

    assert sync(plugin, repo) == 0

    assert (repo / ".claude/skills/groom/SKILL.md").read_text() == "groom"
    assert (repo / ".claude/agents/reviewer.md").read_text() == "reviewer"
    assert (repo / ".claude/work-flow/scripts/s").read_text() == "echo"
    settings = json.loads((repo / ".claude/settings.json").read_text())
    command = settings["hooks"]["Stop"][0]["hooks"][0]["command"]
    assert command == "${CLAUDE_PROJECT_DIR}/.claude/work-flow/scripts/s"


def test_existing_settings_keys_are_preserved(plugin: Path, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / ".claude").mkdir(parents=True)
    (repo / ".claude/settings.json").write_text('{"permissions": {"allow": ["Bash(ls)"]}}')

    assert sync(plugin, repo) == 0

    settings = json.loads((repo / ".claude/settings.json").read_text())
    assert settings["permissions"] == {"allow": ["Bash(ls)"]}
    assert "Stop" in settings["hooks"]


def test_second_run_changes_nothing(
    plugin: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    sync(plugin, repo)
    before = snapshot(repo)
    capsys.readouterr()

    assert sync(plugin, repo) == 0

    assert snapshot(repo) == before
    assert capsys.readouterr().out.strip() == "up to date"


def test_dry_run_writes_nothing(plugin: Path, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()

    assert sync(plugin, repo, "--dry-run") == 0

    assert snapshot(repo) == {}


def test_deletes_only_files_it_created(plugin: Path, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    sync(plugin, repo)
    (repo / ".claude/agents/mine.md").write_text("user's own")
    (plugin / "agents/reviewer.md").unlink()

    assert sync(plugin, repo) == 0

    assert not (repo / ".claude/agents/reviewer.md").exists()
    assert (repo / ".claude/agents/mine.md").read_text() == "user's own"


def test_the_real_plugin_syncs(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()

    assert cli.run(["sync", "--target", str(repo)], "test", bootstrap.build_context()) == 0

    assert (repo / ".claude/skills/hello/SKILL.md").is_file()
