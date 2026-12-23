"""Plan a plain-copy install of the plugin into a repository's ``.claude/`` folder.

The plan is pure: it takes the plugin's files and the repository's current ``.claude/`` files
(paths relative to the plugin root and the repository root) and returns the actions that bring
the repository up to date. Files the install did not create are never changed or deleted; the
install records what it created in a manifest.
"""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

SETTINGS_PATH = ".claude/settings.json"
MANIFEST_PATH = ".claude/work-flow/manifest.json"
HOOKS_SOURCE = "hooks/hooks.json"
PLUGIN_ROOT_VARIABLE = "${CLAUDE_PLUGIN_ROOT}"
INSTALLED_ROOT = "${CLAUDE_PROJECT_DIR}/.claude/work-flow"

type Json = str | int | float | bool | list[Json] | dict[str, Json] | None
type HookTable = dict[str, list[Json]]


class SyncError(ValueError):
    """The repository or the plugin holds a file the sync cannot safely read."""


class Kind(StrEnum):
    """What an action does to one file."""

    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    CONFLICT = "conflict"


@dataclass(frozen=True)
class Action:
    """One change to one file; ``content`` is ``None`` for deletes and conflicts."""

    kind: Kind
    path: str
    content: bytes | None


@dataclass(frozen=True)
class _Manifest:
    files: frozenset[str]
    hooks: HookTable


def destination(plugin_path: str) -> str | None:
    """Return where a plugin file goes in the repository, or ``None`` if it is not copied."""
    top = plugin_path.split("/", 1)[0]
    if top == ".claude-plugin" or plugin_path == HOOKS_SOURCE:
        return None
    if top in {"skills", "agents"}:
        return f".claude/{plugin_path}"
    return f".claude/work-flow/{plugin_path}"


def plan_sync(plugin: Mapping[str, bytes], target: Mapping[str, bytes]) -> tuple[Action, ...]:
    """Return the actions that install ``plugin`` into a repository holding ``target``."""
    manifest = _load_manifest(target.get(MANIFEST_PATH))
    desired = {dest: content for path, content in plugin.items() if (dest := destination(path)) is not None}
    file_actions, owned = _plan_files(desired, target, manifest.files)
    hooks = _plugin_hooks(plugin.get(HOOKS_SOURCE))
    settings = _plan_settings(target.get(SETTINGS_PATH), manifest.hooks, hooks)
    new_manifest = _Manifest(frozenset(owned), hooks)
    manifest_action = _plan_manifest(target.get(MANIFEST_PATH), manifest, new_manifest)
    return (*file_actions, *settings, *manifest_action)


def apply_actions(files: Mapping[str, bytes], actions: Iterable[Action]) -> dict[str, bytes]:
    """Return ``files`` as they are after the actions; conflicts change nothing."""
    result = dict(files)
    for action in actions:
        if action.kind is Kind.DELETE:
            del result[action.path]
        elif action.content is not None:
            result[action.path] = action.content
    return result


def _plan_files(
    desired: Mapping[str, bytes], target: Mapping[str, bytes], owned_before: frozenset[str]
) -> tuple[list[Action], set[str]]:
    actions: list[Action] = []
    owned: set[str] = set()
    for path, content in sorted(desired.items()):
        current = target.get(path)
        if current is None:
            actions.append(Action(Kind.CREATE, path, content))
            owned.add(path)
        elif path in owned_before:
            owned.add(path)
            if current != content:
                actions.append(Action(Kind.UPDATE, path, content))
        elif current != content:
            actions.append(Action(Kind.CONFLICT, path, None))
    actions.extend(Action(Kind.DELETE, path, None) for path in sorted(owned_before - desired.keys()) if path in target)
    return actions, owned


def _plugin_hooks(raw: bytes | None) -> HookTable:
    if raw is None:
        return {}
    document = _parse_object(raw, HOOKS_SOURCE)
    # A plugin without hooks ships no hooks file, so one without the key is a mistake.
    if "hooks" not in document:
        raise SyncError(f"{HOOKS_SOURCE}: missing 'hooks'")
    return _hook_table(_rewrite_root(document["hooks"]), HOOKS_SOURCE)


def _hook_table(value: Json, source: str) -> HookTable:
    if not isinstance(value, dict):
        raise SyncError(f"{source}: 'hooks' must be an object")
    table: HookTable = {}
    for event, entries in value.items():
        if not isinstance(entries, list):
            raise SyncError(f"{source}: 'hooks.{event}' must be a list")
        table[event] = entries
    return table


def _rewrite_root(value: Json) -> Json:
    if isinstance(value, str):
        return value.replace(PLUGIN_ROOT_VARIABLE, INSTALLED_ROOT)
    if isinstance(value, list):
        return [_rewrite_root(item) for item in value]
    if isinstance(value, dict):
        return {key: _rewrite_root(item) for key, item in value.items()}
    return value


def _plan_settings(raw: bytes | None, old: HookTable, new: HookTable) -> list[Action]:
    if not old and not new:
        return []
    settings = {} if raw is None else _parse_object(raw, SETTINGS_PATH)
    merged = _merge_hooks(settings, old, new)
    if raw is not None and merged == settings:
        return []
    kind = Kind.CREATE if raw is None else Kind.UPDATE
    return [Action(kind, SETTINGS_PATH, _dump(merged))]


def _merge_hooks(settings: dict[str, Json], old: HookTable, new: HookTable) -> dict[str, Json]:
    # A settings file without a hooks key has no hooks yet; any other missing key is not ours.
    hooks = _hook_table(settings["hooks"], SETTINGS_PATH) if "hooks" in settings else {}
    for event in sorted(old.keys() | new.keys()):
        kept = [entry for entry in hooks.get(event, []) if entry not in old.get(event, [])]
        entries = kept + new.get(event, [])
        if entries:
            hooks[event] = entries
        else:
            hooks.pop(event, None)
    merged = dict(settings)
    if hooks or "hooks" in settings:
        merged["hooks"] = {**hooks}
    return merged


def _load_manifest(raw: bytes | None) -> _Manifest:
    if raw is None:
        return _Manifest(frozenset(), {})
    document = _parse_object(raw, MANIFEST_PATH)
    # _plan_manifest always writes both fields, so a manifest without one is not ours.
    if not {"files", "hooks"} <= document.keys():
        raise SyncError(f"{MANIFEST_PATH}: expected 'files' list and 'hooks' object")
    files = document["files"]
    hooks = document["hooks"]
    if not isinstance(files, list) or not isinstance(hooks, dict):
        raise SyncError(f"{MANIFEST_PATH}: expected 'files' list and 'hooks' object")
    return _Manifest(frozenset(str(path) for path in files), _hook_table(hooks, MANIFEST_PATH))


def _plan_manifest(raw: bytes | None, old: _Manifest, new: _Manifest) -> list[Action]:
    if new == old and raw is not None:
        return []
    if raw is None and not new.files and not new.hooks:
        return []
    kind = Kind.CREATE if raw is None else Kind.UPDATE
    document: Json = {"files": [*sorted(new.files)], "hooks": {**new.hooks}}
    return [Action(kind, MANIFEST_PATH, _dump(document))]


def _parse_object(raw: bytes, name: str) -> dict[str, Json]:
    try:
        document = json.loads(raw)
    except ValueError as error:
        raise SyncError(f"{name} is not valid JSON: {error}") from error
    if not isinstance(document, dict):
        raise SyncError(f"{name} must hold a JSON object")
    return document


def _dump(document: Json) -> bytes:
    return (json.dumps(document, indent=2) + "\n").encode()
