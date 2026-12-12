"""Local filesystem access."""

from pathlib import Path


def read_text_lossy(path: str) -> str:
    """Read a file as UTF-8, replacing undecodable bytes so binary files can still be scanned."""
    return Path(path).read_bytes().decode("utf-8", errors="replace")


def read_text_if_exists(path: Path) -> str | None:
    """Read a UTF-8 file, or return ``None`` if it does not exist."""
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
