import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.sync import (
    MANIFEST_PATH,
    SETTINGS_PATH,
    Action,
    Kind,
    SyncError,
    apply_actions,
    plan_sync,
)

HOOKS = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python3 ${CLAUDE_PLUGIN_ROOT}/scripts/s.py"}]}]}}
PLUGIN = {
    ".claude-plugin/plugin.json": b"{}",
    "skills/groom/SKILL.md": b"groom",
    "agents/reviewer.md": b"reviewer",
    "scripts/s.py": b"print()",
    "hooks/hooks.json": json.dumps(HOOKS).encode(),
}
REWRITTEN = "python3 ${CLAUDE_PROJECT_DIR}/.claude/work-flow/scripts/s.py"


def by_path(actions: tuple[Action, ...]) -> dict[str, Action]:
    return {action.path: action for action in actions}


def settings_of(actions: tuple[Action, ...]) -> dict[str, object]:
    content = by_path(actions)[SETTINGS_PATH].content
    assert content is not None
    result: dict[str, object] = json.loads(content)
    return result


def test_fresh_repo_creates_every_file_settings_and_manifest() -> None:
    actions = by_path(plan_sync(PLUGIN, {}))

    assert {path: a.kind for path, a in actions.items()} == {
        ".claude/skills/groom/SKILL.md": Kind.CREATE,
        ".claude/agents/reviewer.md": Kind.CREATE,
        ".claude/work-flow/scripts/s.py": Kind.CREATE,
        SETTINGS_PATH: Kind.CREATE,
        MANIFEST_PATH: Kind.CREATE,
    }
    assert actions[".claude/skills/groom/SKILL.md"].content == b"groom"


def test_plugin_root_is_rewritten_to_the_repo_copy() -> None:
    settings = settings_of(plan_sync(PLUGIN, {}))

    assert settings == {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": REWRITTEN}]}]}}


def test_other_settings_keys_and_hooks_are_preserved() -> None:
    mine = {"type": "command", "command": "echo mine"}
    existing = {"model": "x", "hooks": {"Stop": [{"hooks": [mine]}], "PreToolUse": []}}

    settings = settings_of(plan_sync(PLUGIN, {SETTINGS_PATH: json.dumps(existing).encode()}))

    assert settings["model"] == "x"
    hooks = settings["hooks"]
    assert isinstance(hooks, dict)
    assert hooks["PreToolUse"] == []
    assert hooks["Stop"][0] == {"hooks": [mine]}
    assert len(hooks["Stop"]) == 2


def test_settings_without_a_hooks_key_gain_the_plugin_hooks() -> None:
    settings = settings_of(plan_sync(PLUGIN, {SETTINGS_PATH: b'{"model": "x"}'}))

    assert settings == {
        "model": "x",
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": REWRITTEN}]}]},
    }


def test_second_run_plans_nothing() -> None:
    first = apply_actions({}, plan_sync(PLUGIN, {}))

    assert plan_sync(PLUGIN, first) == ()


def test_changed_plugin_file_updates_the_owned_copy() -> None:
    synced = apply_actions({}, plan_sync(PLUGIN, {}))

    actions = by_path(plan_sync({**PLUGIN, "agents/reviewer.md": b"v2"}, synced))

    assert actions[".claude/agents/reviewer.md"] == Action(Kind.UPDATE, ".claude/agents/reviewer.md", b"v2")


def test_changed_hooks_replace_the_ones_added_before() -> None:
    synced = apply_actions({}, plan_sync(PLUGIN, {}))
    new_hooks = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "new"}]}]}}

    plan = plan_sync({**PLUGIN, "hooks/hooks.json": json.dumps(new_hooks).encode()}, synced)

    assert settings_of(plan) == new_hooks


def test_file_dropped_from_plugin_is_deleted_only_if_owned() -> None:
    synced = apply_actions({}, plan_sync(PLUGIN, {}))
    without_agent = {k: v for k, v in PLUGIN.items() if k != "agents/reviewer.md"}

    actions = by_path(plan_sync(without_agent, synced))

    assert actions[".claude/agents/reviewer.md"] == Action(Kind.DELETE, ".claude/agents/reviewer.md", None)


def test_existing_unowned_file_with_other_content_is_a_conflict() -> None:
    target = {".claude/agents/reviewer.md": b"user's own"}

    actions = by_path(plan_sync(PLUGIN, target))

    assert actions[".claude/agents/reviewer.md"] == Action(Kind.CONFLICT, ".claude/agents/reviewer.md", None)


def test_existing_unowned_identical_file_is_left_alone() -> None:
    actions = by_path(plan_sync(PLUGIN, {".claude/agents/reviewer.md": b"reviewer"}))

    assert ".claude/agents/reviewer.md" not in actions


def test_plugin_without_hooks_leaves_settings_alone() -> None:
    no_hooks = {k: v for k, v in PLUGIN.items() if k != "hooks/hooks.json"}

    assert SETTINGS_PATH not in by_path(plan_sync(no_hooks, {}))


def test_invalid_settings_json_is_an_error_not_an_overwrite() -> None:
    with pytest.raises(SyncError, match=r"settings\.json"):
        plan_sync(PLUGIN, {SETTINGS_PATH: b"{not json"})


def test_settings_that_are_not_an_object_are_an_error() -> None:
    with pytest.raises(SyncError, match=r"settings\.json"):
        plan_sync(PLUGIN, {SETTINGS_PATH: b"[]"})


def test_invalid_manifest_is_an_error() -> None:
    with pytest.raises(SyncError, match="manifest"):
        plan_sync(PLUGIN, {MANIFEST_PATH: b"nope"})


def test_apply_deletes_and_ignores_conflicts() -> None:
    files = {"a": b"1", "b": b"2"}
    actions = (Action(Kind.DELETE, "a", None), Action(Kind.CONFLICT, "b", None))

    assert apply_actions(files, actions) == {"b": b"2"}


SEGMENTS = ("a", "b", "c.md", "d.py")
PLUGIN_PATHS = tuple(
    f"{top}/{rest}" for top in ("skills/x", "skills/y", "agents", "scripts", "lib") for rest in SEGMENTS
)
TARGET_PATHS = tuple(
    f".claude/{top}/{rest}" for top in ("skills/x", "agents", "work-flow/scripts", "other") for rest in SEGMENTS
)
# sync.py compares contents only with `is None` and `!=`; b"" catches a mutant that turns an `is None`
# check into a truthiness test.
CONTENTS = (b"", b"a", b"b")


def trees(paths: tuple[str, ...]) -> st.SearchStrategy[dict[str, bytes]]:
    """Trees over ``paths``: byte i of one draw, modulo 4, leaves path i out (0) or picks its contents.

    One byte string per tree keeps these property tests well under the 3 s limit (TASK-70); a dictionary
    strategy spends most of its time drawing and de-duplicating keys. Each byte is drawn on its own, so
    every path is equally likely to be present.
    """
    return st.binary(min_size=len(paths), max_size=len(paths)).map(
        lambda slots: {path: CONTENTS[slot % 4 - 1] for path, slot in zip(paths, slots, strict=True) if slot % 4}
    )


plugin_trees = trees(PLUGIN_PATHS)
target_trees = trees(TARGET_PATHS)


@given(plugin_trees, target_trees)
def test_planning_after_applying_plans_nothing_but_conflicts(
    plugin: dict[str, bytes], target: dict[str, bytes]
) -> None:
    synced = apply_actions(target, plan_sync(plugin, target))

    assert all(a.kind is Kind.CONFLICT for a in plan_sync(plugin, synced))


@given(plugin_trees, target_trees)
def test_never_touches_an_existing_file_it_does_not_own(plugin: dict[str, bytes], target: dict[str, bytes]) -> None:
    for action in plan_sync(plugin, target):
        if action.path in target and action.path not in {SETTINGS_PATH, MANIFEST_PATH}:
            assert action.kind is Kind.CONFLICT


def test_hooks_source_must_hold_an_object() -> None:
    with pytest.raises(SyncError, match=r"hooks\.json: 'hooks' must be an object"):
        plan_sync({"hooks/hooks.json": b'{"hooks": []}'}, {})


def test_hooks_source_without_a_hooks_key_is_an_error() -> None:
    # A plugin without hooks ships no hooks.json; one without the key is a typo, not "no hooks".
    with pytest.raises(SyncError, match=r"hooks\.json: missing 'hooks'"):
        plan_sync({"hooks/hooks.json": b'{"Stop": []}'}, {})


def test_settings_hooks_must_be_an_object() -> None:
    with pytest.raises(SyncError, match="'hooks' must be an object"):
        plan_sync(PLUGIN, {SETTINGS_PATH: b'{"hooks": 1}'})


def test_manifest_fields_must_have_the_right_types() -> None:
    with pytest.raises(SyncError, match="manifest"):
        plan_sync(PLUGIN, {MANIFEST_PATH: b'{"files": {}}'})


@pytest.mark.parametrize("document", [b'{"files": {}, "hooks": {}}', b'{"files": [], "hooks": []}'])
def test_manifest_fields_present_with_the_wrong_types_are_an_error(document: bytes) -> None:
    with pytest.raises(SyncError, match="manifest"):
        plan_sync(PLUGIN, {MANIFEST_PATH: document})


@pytest.mark.parametrize("document", [b'{"files": []}', b'{"hooks": {}}', b"{}"])
def test_manifest_missing_a_field_is_an_error(document: bytes) -> None:
    # sync always writes both fields, so a manifest without one was not written by it.
    with pytest.raises(SyncError, match="manifest"):
        plan_sync(PLUGIN, {MANIFEST_PATH: document})


def test_manifest_with_an_extra_field_is_still_read() -> None:
    manifest = {"files": ["a.md"], "hooks": {}, "note": "added by hand"}

    actions = by_path(plan_sync({}, {MANIFEST_PATH: json.dumps(manifest).encode(), "a.md": b"x"}))

    assert actions["a.md"].kind is Kind.DELETE


def test_non_string_hook_values_are_kept() -> None:
    hooks = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x", "timeout": 30}]}]}}

    settings = settings_of(plan_sync({"hooks/hooks.json": json.dumps(hooks).encode()}, {}))

    assert settings == hooks


def test_hooks_dropped_from_plugin_are_removed_with_their_empty_event() -> None:
    synced = apply_actions({}, plan_sync(PLUGIN, {}))
    without_hooks = {k: v for k, v in PLUGIN.items() if k != "hooks/hooks.json"}

    assert settings_of(plan_sync(without_hooks, synced)) == {"hooks": {}}


def test_removing_our_hooks_does_not_add_a_hooks_key_that_was_never_there() -> None:
    manifest = {"files": [], "hooks": {"Stop": [{"hooks": []}]}}
    target = {SETTINGS_PATH: b'{"model": "x"}', MANIFEST_PATH: json.dumps(manifest).encode()}

    actions = by_path(plan_sync({}, target))

    assert SETTINGS_PATH not in actions
    assert actions[MANIFEST_PATH].kind is Kind.UPDATE


def test_owned_copy_is_updated_whichever_way_the_content_sorts() -> None:
    synced = apply_actions({}, plan_sync(PLUGIN, {}))

    actions = by_path(plan_sync({**PLUGIN, "agents/reviewer.md": b"a"}, synced))

    assert actions[".claude/agents/reviewer.md"] == Action(Kind.UPDATE, ".claude/agents/reviewer.md", b"a")


def test_equal_content_is_compared_by_value_not_identity() -> None:
    synced = apply_actions({}, plan_sync(PLUGIN, {}))
    copy = bytes(bytearray(b"reviewer"))

    owned = by_path(plan_sync(PLUGIN, {**synced, ".claude/agents/reviewer.md": copy}))
    unowned = by_path(plan_sync(PLUGIN, {".claude/agents/reviewer.md": copy}))

    assert ".claude/agents/reviewer.md" not in owned
    assert ".claude/agents/reviewer.md" not in unowned


def test_apply_writes_an_update() -> None:
    actions = (Action(Kind.UPDATE, "a", b"new"),)

    assert apply_actions({"a": b"old"}, actions) == {"a": b"new"}


def test_settings_are_written_with_two_space_indent_and_a_final_newline() -> None:
    content = by_path(plan_sync(PLUGIN, {}))[SETTINGS_PATH].content
    assert content is not None

    assert content == (json.dumps(json.loads(content), indent=2) + "\n").encode()


@pytest.mark.parametrize(
    ("plugin", "target", "source"),
    [
        ({"hooks/hooks.json": b'{"hooks": {"Stop": {}}}'}, {}, "hooks.json"),
        (PLUGIN, {SETTINGS_PATH: b'{"hooks": {"Stop": {}}}'}, "settings.json"),
    ],
)
def test_the_entries_of_a_hook_event_must_be_a_list(
    plugin: dict[str, bytes], target: dict[str, bytes], source: str
) -> None:
    with pytest.raises(SyncError, match=rf"{source}: 'hooks\.Stop' must be a list"):
        plan_sync(plugin, target)
