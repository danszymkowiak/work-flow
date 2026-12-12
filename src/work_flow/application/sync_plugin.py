"""Use case: install the plugin into a repository by plain copy."""

from typing import Protocol

from work_flow.domain.sync import Action, Kind, plan_sync


class Filesystem(Protocol):
    """Reads file trees and applies sync actions."""

    def read_tree(self, root: str, under: str) -> dict[str, bytes]:
        """Return the files below ``root/under``, keyed by their path relative to ``root``."""
        ...

    def apply(self, root: str, action: Action) -> None:
        """Carry out one create, update or delete below ``root``."""
        ...


def sync_plugin(
    plugin_root: str, repo_root: str, filesystem: Filesystem, *, dry_run: bool
) -> tuple[Action, ...]:
    """Plan the install and, unless ``dry_run``, apply every action that is not a conflict."""
    plugin = filesystem.read_tree(plugin_root, "")
    target = filesystem.read_tree(repo_root, ".claude")
    actions = plan_sync(plugin, target)
    if not dry_run:
        for action in actions:
            if action.kind is not Kind.CONFLICT:
                filesystem.apply(repo_root, action)
    return actions
