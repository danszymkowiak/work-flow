"""Read the YAML frontmatter of skill and agent files (flat ``key: value`` lines only)."""

from pathlib import Path


def frontmatter(path: Path) -> dict[str, str]:
    """Return the ``key: value`` pairs between the opening ``---`` lines of ``path``."""
    lines = path.read_text().splitlines()
    assert lines[0] == "---", f"{path} has no frontmatter"
    end = lines.index("---", 1)
    pairs = (line.split(":", 1) for line in lines[1:end] if ":" in line)
    return {key.strip(): value.strip() for key, value in pairs}
