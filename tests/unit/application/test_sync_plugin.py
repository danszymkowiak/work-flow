from tests.fakes import FakeFilesystem
from work_flow.application.sync_plugin import sync_plugin
from work_flow.domain.sync import Action, Kind

PLUGIN = {"agents/reviewer.md": b"r", "skills/s/SKILL.md": b"s"}


def test_applies_every_change_to_the_repo() -> None:
    fs = FakeFilesystem({"plugin": PLUGIN, "repo": {"README.md": b"outside .claude"}})

    actions = sync_plugin("plugin", "repo", fs, dry_run=False)

    assert [a for _, a in fs.applied] == list(actions)
    assert {root for root, _ in fs.applied} == {"repo"}


def test_dry_run_applies_nothing() -> None:
    fs = FakeFilesystem({"plugin": PLUGIN, "repo": {}})

    actions = sync_plugin("plugin", "repo", fs, dry_run=True)

    assert actions
    assert fs.applied == []


def test_conflicts_are_reported_not_applied() -> None:
    fs = FakeFilesystem({"plugin": PLUGIN, "repo": {".claude/agents/reviewer.md": b"mine"}})

    actions = sync_plugin("plugin", "repo", fs, dry_run=False)

    assert Action(Kind.CONFLICT, ".claude/agents/reviewer.md", None) in actions
    assert all(a.kind is not Kind.CONFLICT for _, a in fs.applied)
