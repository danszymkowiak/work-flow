from pathlib import Path

import pytest

from tests.integration.frontmatter import frontmatter

pytestmark = pytest.mark.integration

AGENTS = Path(__file__).resolve().parents[2] / "plugins/work-flow/agents"


def test_reviewer_is_read_only_and_inherits_the_model() -> None:
    meta = frontmatter(AGENTS / "reviewer.md")

    assert meta["name"] == "reviewer"
    assert meta["tools"] == "Read, Grep, Glob"
    assert meta["model"] == "inherit"


def test_redteam_is_read_only() -> None:
    meta = frontmatter(AGENTS / "redteam.md")

    assert meta["name"] == "redteam"
    assert meta["tools"] == "Read, Grep, Glob"
