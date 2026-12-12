import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]


def test_marketplace_lists_qkit_and_the_probe_from_their_folders() -> None:
    marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())

    assert marketplace["name"] == "qkit"
    entries = {entry["name"]: entry for entry in marketplace["plugins"]}
    assert set(entries) == {"qkit", "qkit-probe"}
    for name, entry in entries.items():
        manifest = json.loads((ROOT / entry["source"] / ".claude-plugin/plugin.json").read_text())
        assert manifest["name"] == name


def test_plugin_manifest_names_qkit_without_a_version_until_release() -> None:
    plugin = json.loads((ROOT / "plugins/qkit/.claude-plugin/plugin.json").read_text())

    assert plugin["name"] == "qkit"
    assert "version" not in plugin
