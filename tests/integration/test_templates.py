import json
import shutil
import subprocess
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
