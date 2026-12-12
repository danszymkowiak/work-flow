import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]


def test_marketplace_lists_work_flow_and_the_probe_from_their_folders() -> None:
    marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())

    assert marketplace["name"] == "work-flow"
    entries = {entry["name"]: entry for entry in marketplace["plugins"]}
    assert set(entries) == {"work-flow", "work-flow-probe"}
    for name, entry in entries.items():
        manifest = json.loads((ROOT / entry["source"] / ".claude-plugin/plugin.json").read_text())
        assert manifest["name"] == name


def test_plugin_manifest_names_work_flow_without_a_version_until_release() -> None:
    plugin = json.loads((ROOT / "plugins/work-flow/.claude-plugin/plugin.json").read_text())

    assert plugin["name"] == "work-flow"
    assert "version" not in plugin
