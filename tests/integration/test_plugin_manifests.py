import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]


def test_marketplace_lists_qkit_from_the_plugin_folder() -> None:
    marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())

    assert marketplace["name"] == "qkit"
    [entry] = marketplace["plugins"]
    assert entry["name"] == "qkit"
    assert (ROOT / entry["source"] / ".claude-plugin/plugin.json").is_file()


def test_plugin_manifest_names_qkit_without_a_version_until_release() -> None:
    plugin = json.loads((ROOT / "plugins/qkit/.claude-plugin/plugin.json").read_text())

    assert plugin["name"] == "qkit"
    assert "version" not in plugin
