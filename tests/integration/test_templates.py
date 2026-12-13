import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"


def yaml_frontmatter(path: Path) -> dict[str, object]:
    text = path.read_text()
    assert text.startswith("---\n"), f"{path} has no frontmatter"
    document = yaml.safe_load(text.split("---\n", 2)[1])
    assert isinstance(document, dict)
    return document


@pytest.mark.parametrize("name", ["pipelines.md", "tests.md"])
def test_rules_have_a_paths_list(name: str) -> None:
    paths = yaml_frontmatter(TEMPLATES / "rules" / name)["paths"]

    assert isinstance(paths, list)
    assert paths
    assert all(isinstance(p, str) for p in paths)


def test_settings_template_parses_and_keeps_auto_memory_on_for_debrief() -> None:
    settings = json.loads((TEMPLATES / "settings.json").read_text())

    assert settings["autoMemoryEnabled"] is True
    assert "work-flow@work-flow" in settings["enabledPlugins"]


@pytest.mark.parametrize("path", sorted(TEMPLATES.rglob("*.yml")), ids=str)
def test_yaml_templates_parse(path: Path) -> None:
    assert yaml.safe_load(path.read_text()) is not None


def test_backlog_snippet_lists_definition_of_done_items() -> None:
    snippet = yaml.safe_load((TEMPLATES / "backlog-config-snippet.yml").read_text())

    assert all(isinstance(item, str) for item in snippet["definition_of_done"])


def test_check_script_passes_shellcheck() -> None:
    shellcheck = shutil.which("shellcheck")
    assert shellcheck is not None, "shellcheck-py is a dev dependency"

    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [shellcheck, str(TEMPLATES / "scripts/check.sh")],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout


def test_importlinter_template_parses_with_contracts() -> None:
    document = tomllib.loads((TEMPLATES / "importlinter.toml").read_text())

    contracts = document["tool"]["importlinter"]["contracts"]
    assert {contract["type"] for contract in contracts} == {"layers", "forbidden"}


SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "sample_repo"
LIB = Path(__file__).resolve().parents[2] / "plugins" / "work-flow" / "lib"


def run_backlog_lint(repo: Path, lib: Path | None) -> subprocess.CompletedProcess[str]:
    script = repo / "scripts" / "backlog_lint.py"
    script.parent.mkdir(exist_ok=True)
    shutil.copy(TEMPLATES / "scripts" / "backlog_lint.py", script)
    env = {k: v for k, v in os.environ.items() if k != "WORK_FLOW_LIB"}
    if lib is not None:
        env["WORK_FLOW_LIB"] = str(lib)
    return subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, "-I", "-S", str(script)],
        capture_output=True,
        text=True,
        env=env,
        cwd=repo.parent,
        check=False,
    )


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    return Path(shutil.copytree(SAMPLE, tmp_path / "sample"))


def test_backlog_lint_flags_the_planted_task_in_the_sample_repo(sample: Path) -> None:
    result = run_backlog_lint(sample, LIB)

    assert result.returncode == 1
    assert result.stderr.splitlines() == [
        "backlog/tasks/task-3 - Load-items-from-a-CSV-file.md:"
        " TASK-3 is In Progress without acceptance criteria"
    ]


def test_backlog_lint_passes_once_the_task_has_criteria(sample: Path) -> None:
    [task] = sample.glob("backlog/tasks/task-3 - *.md")
    with task.open("a") as file:
        file.write("\n## Acceptance Criteria\n<!-- AC:BEGIN -->\n- [ ] #1 x\n<!-- AC:END -->\n")

    assert run_backlog_lint(sample, LIB).returncode == 0


def test_backlog_lint_finds_the_plain_copy_install(sample: Path) -> None:
    shutil.copytree(LIB, sample / ".claude" / "work-flow" / "lib")

    assert run_backlog_lint(sample, None).returncode == 1


def test_backlog_lint_without_work_flow_exits_2(sample: Path) -> None:
    result = run_backlog_lint(sample, None)

    assert result.returncode == 2
    assert "WORK_FLOW_LIB" in result.stderr
