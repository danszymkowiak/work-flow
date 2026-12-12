"""Memory grooming: decide which stored memories to promote, expire or re-check.

Entries come from the command in ``WORK_FLOW_MEMORY_CMD`` as a JSON list of objects with ``id``,
``text``, ``source``, ``created``, ``last_used`` (``null`` if never used) and ``hits``.
"""

import json
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

DEFAULT_PROMOTE_HITS = 3
EXPIRE_AFTER_DAYS = 90
RECHECK_AFTER_DAYS = 30
_TEXT_FIELDS = ("id", "text", "source")


class MemoryFormatError(ValueError):
    """The memory command printed something that is not a list of valid entries."""


class Proposal(Enum):
    """What groom proposes for one memory entry, with where it should go."""

    PROMOTE = ("promote", "a project rule: CLAUDE.md or a .claude/rules/ file")
    EXPIRE = ("expire", "delete from the memory store")
    RECHECK = ("re-check", "verify against the current code; update or delete it")

    def __init__(self, label: str, destination: str) -> None:
        self.label = label
        self.destination = destination


@dataclass(frozen=True)
class MemoryEntry:
    """One stored memory."""

    id: str
    text: str
    source: str
    created: date
    last_used: date | None
    hits: int


def parse_promote_hits(raw: str | None) -> tuple[int, str | None]:
    """Return the promotion threshold from the environment value, and a warning if invalid."""
    if raw is None:
        return DEFAULT_PROMOTE_HITS, None
    if raw.isdigit() and int(raw) > 0:
        return int(raw), None
    return DEFAULT_PROMOTE_HITS, (
        f"WORK_FLOW_PROMOTE_HITS={raw!r} is not a positive number; using {DEFAULT_PROMOTE_HITS}"
    )


def parse_entries(raw: str) -> list[MemoryEntry]:
    """Parse the memory command's output; raise ``MemoryFormatError`` naming the problem."""
    try:
        document = json.loads(raw)
    except ValueError as error:
        raise MemoryFormatError(f"memory command output is not valid JSON: {error}") from error
    if not isinstance(document, list):
        raise MemoryFormatError("memory command output must be a JSON list of entries")
    return [_entry(index, item) for index, item in enumerate(document)]


def _entry(index: int, item: object) -> MemoryEntry:
    where = f"memory entry {index}"
    if not isinstance(item, dict):
        raise MemoryFormatError(f"{where} is not an object")
    missing = {*_TEXT_FIELDS, "created", "last_used", "hits"} - item.keys()
    if missing:
        raise MemoryFormatError(f"{where} is missing {', '.join(sorted(missing))}")
    for field in _TEXT_FIELDS:
        if not isinstance(item[field], str):
            raise MemoryFormatError(f"{where}: {field} must be a string")
    hits = item["hits"]
    if not isinstance(hits, int) or isinstance(hits, bool):
        raise MemoryFormatError(f"{where}: hits must be an integer")
    last_used = item["last_used"]
    return MemoryEntry(
        id=item["id"],
        text=item["text"],
        source=item["source"],
        created=_date(item["created"], where),
        last_used=None if last_used is None else _date(last_used, where),
        hits=hits,
    )


def _date(value: object, where: str) -> date:
    try:
        return datetime.fromisoformat(str(value)).date()
    except ValueError as error:
        raise MemoryFormatError(f"{where}: {value!r} is not an ISO date") from error


def classify(entry: MemoryEntry, today: date, promote_hits: int) -> Proposal | None:
    """Return the proposal for one entry, or ``None`` if it needs nothing."""
    if entry.hits >= promote_hits:
        return Proposal.PROMOTE
    idle_since = entry.last_used or entry.created
    if (today - idle_since).days >= EXPIRE_AFTER_DAYS:
        return Proposal.EXPIRE
    if (today - entry.created).days >= RECHECK_AFTER_DAYS:
        return Proposal.RECHECK
    return None
