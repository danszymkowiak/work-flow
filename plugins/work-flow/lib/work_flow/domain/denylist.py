"""Denylist matching: find terms that must never appear in this repository."""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Match:
    """A denied term found on one line of one file."""

    path: str
    line: int
    term: str


def parse_denylist(text: str) -> tuple[str, ...]:
    """Return the terms in a denylist: one per line, skipping blank and ``#`` lines."""
    stripped = (line.strip() for line in text.splitlines())
    return tuple(line for line in stripped if line and not line.startswith("#"))


def find_matches(path: str, text: str, terms: Sequence[str]) -> list[Match]:
    """Return every term found in ``text``, case-insensitively, with its line number."""
    folded_terms = [(term, term.casefold()) for term in terms]
    return [
        Match(path, number, term)
        for number, line in enumerate(text.splitlines(), start=1)
        for term, folded in folded_terms
        if folded in line.casefold()
    ]
