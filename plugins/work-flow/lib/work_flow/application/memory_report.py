"""Use case: the memory pass of groom."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from work_flow.domain.memory import Proposal, classify, parse_entries

CommandRunner = Callable[[str], str]


class CommandFailedError(RuntimeError):
    """The memory command could not be run or exited with an error."""


@dataclass(frozen=True)
class ReportRow:
    """One memory entry and what groom proposes for it."""

    entry_id: str
    proposal: Proposal
    text: str


def memory_report(
    command: str | None, today: date, promote_hits: int, run: CommandRunner
) -> list[ReportRow]:
    """Run the memory command and propose an action per entry; nothing if no command is set."""
    if not command:
        return []
    rows = []
    for entry in parse_entries(run(command)):
        proposal = classify(entry, today, promote_hits)
        if proposal is not None:
            rows.append(ReportRow(entry.id, proposal, entry.text))
    return rows
