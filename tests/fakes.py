"""In-memory fakes of the application ports, shared by the unit tests."""

from work_flow.domain.sync import Action, apply_actions


class FakeFilesystem:
    """Holds file trees by root; records and applies sync actions."""

    def __init__(self, trees: dict[str, dict[str, bytes]]) -> None:
        self.trees = trees
        self.applied: list[tuple[str, Action]] = []

    def read_tree(self, root: str, under: str) -> dict[str, bytes]:
        prefix = f"{under}/" if under else ""
        return {k: v for k, v in self.trees.get(root, {}).items() if k.startswith(prefix)}

    def apply(self, root: str, action: Action) -> None:
        self.applied.append((root, action))
        self.trees[root] = apply_actions(self.trees.get(root, {}), [action])
