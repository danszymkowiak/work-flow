from pathlib import Path

import pytest

from tests.integration.frontmatter import frontmatter

pytestmark = pytest.mark.integration

SKILLS = Path(__file__).resolve().parents[2] / "plugins/qkit/skills"
MANUAL_ONLY = ["hello", "simplify"]
MODEL_INVOCABLE = ["write-task"]


@pytest.mark.parametrize("skill", MANUAL_ONLY + MODEL_INVOCABLE)
def test_skill_name_matches_its_folder(skill: str) -> None:
    assert frontmatter(SKILLS / skill / "SKILL.md")["name"] == skill


@pytest.mark.parametrize("skill", MANUAL_ONLY)
def test_manual_only_skills_disable_model_invocation(skill: str) -> None:
    assert frontmatter(SKILLS / skill / "SKILL.md")["disable-model-invocation"] == "true"


@pytest.mark.parametrize("skill", MODEL_INVOCABLE)
def test_model_invocable_skills_do_not_disable_it(skill: str) -> None:
    assert "disable-model-invocation" not in frontmatter(SKILLS / skill / "SKILL.md")
