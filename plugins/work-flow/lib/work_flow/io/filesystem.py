"""Local filesystem access."""

from pathlib import Path

from work_flow.domain.sync import Action, Kind


def read_text_lossy(path: str) -> str:
    """Read a file as UTF-8, replacing undecodable bytes so binary files can still be scanned."""
    return Path(path).read_bytes().decode("utf-8", errors="replace")


def read_text_if_exists(path: Path) -> str | None:
    """Read a UTF-8 file, or return ``None`` if it does not exist."""
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


class LocalFilesystem:
    """Reads file trees and applies sync actions on the local disk."""

    def read_tree(self, root: str, under: str) -> dict[str, bytes]:
        """Return the files below ``root/under``, keyed by their path relative to ``root``."""
        base = Path(root)
        start = base / under
        if not start.is_dir():
            return {}
        return {
            path.relative_to(base).as_posix(): path.read_bytes()
            for path in sorted(start.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts
        }

    def apply(self, root: str, action: Action) -> None:
        """Carry out one create, update or delete below ``root``."""
        path = Path(root) / action.path
        if action.kind is Kind.DELETE:
            path.unlink()
        elif action.content is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(action.content)
