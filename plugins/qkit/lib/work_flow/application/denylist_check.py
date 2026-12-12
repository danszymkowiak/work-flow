"""Use case: check files against the denylist before a commit."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from work_flow.domain.denylist import Match, find_matches, parse_denylist

TextReader = Callable[[str], str]


@dataclass(frozen=True)
class DenylistReport:
    """Matches found, and warnings about what could not be checked."""

    matches: list[Match]
    warnings: list[str]

    @property
    def failed(self) -> bool:
        """True when any denied term was found."""
        return bool(self.matches)


def check_files(
    paths: Sequence[str], denylist_text: str | None, read: TextReader
) -> DenylistReport:
    """Check each path's text against the denylist; ``None`` means no denylist exists."""
    if denylist_text is None:
        return DenylistReport([], ["no denylist found: nothing was checked"])
    terms = parse_denylist(denylist_text)
    if not terms:
        return DenylistReport([], ["denylist has no terms: nothing was checked"])
    matches = [match for path in paths for match in find_matches(path, read(path), terms)]
    return DenylistReport(matches, [])
