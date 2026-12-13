import re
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


def endlesstask_step(number: int) -> str:
    text = (AGENTS.parent / "skills/endlesstask/SKILL.md").read_text(encoding="utf-8")
    loop = text.split("## The loop", 1)[1].split("\n## ", 1)[0]
    return " ".join(loop.split(f"\n{number}. ", 1)[1].split(f"\n{number + 1}. ", 1)[0].split())


def test_endlesstask_records_the_base_commit_when_a_task_starts() -> None:
    start = endlesstask_step(3)

    assert '-s "In Progress"' in start
    assert '`backlog task edit <id> --append-notes "Base: $(git rev-parse HEAD)"`' in start
    assert "no `Base:` line yet" in start


def test_endlesstask_gives_the_reviewer_the_diff_from_the_base() -> None:
    step = endlesstask_step(5)
    meta = frontmatter(AGENTS / "reviewer.md")

    assert "Bash" not in meta["tools"]
    assert "`work-flow:reviewer`" in step
    assert "cannot run git" in step
    assert "`git diff <base>`" in step
    assert "`git diff HEAD`" not in step
    assert "`git status --short`" in step
    assert re.search(
        r"into the prompt, or save it to a scratch file and pass its absolute path", step
    )


def test_endlesstask_passes_history_when_the_reviewer_asks_for_it() -> None:
    step = endlesstask_step(5)
    history = step.split("needs history", 1)[1]

    assert "`git show <rev>:<path>`" in history
    assert "`git log -p -- <path>`" in history
    assert "review again" in history


def test_reviewer_knows_what_it_is_given_is_the_change_and_it_cannot_run_git() -> None:
    body = (AGENTS / "reviewer.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]
    inputs = " ".join(body.split("## Input", 1)[1].split("\n## ", 1)[0].split())

    assert (
        "You cannot run git: what the caller gives you (diff text, a diff file or a list of files)"
        " is the change." in inputs
    )
    assert re.search(r"say so in one line", inputs.split("cannot run git", 1)[1])
