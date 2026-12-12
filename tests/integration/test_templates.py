import json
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


def test_settings_template_parses_and_turns_auto_memory_off() -> None:
    settings = json.loads((TEMPLATES / "settings.json").read_text())

    assert settings["autoMemoryEnabled"] is False
    assert "qkit@qkit" in settings["enabledPlugins"]


@pytest.mark.parametrize("path", sorted(TEMPLATES.rglob("*.yml")), ids=str)
def test_yaml_templates_parse(path: Path) -> None:
    assert yaml.safe_load(path.read_text()) is not None


def test_backlog_snippet_lists_definition_of_done_items() -> None:
    snippet = yaml.safe_load((TEMPLATES / "backlog-config-snippet.yml").read_text())

    assert all(isinstance(item, str) for item in snippet["definition_of_done"])
