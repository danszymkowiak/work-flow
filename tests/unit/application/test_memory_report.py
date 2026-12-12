import json
from datetime import date

from work_flow.application.memory_report import ReportRow, memory_report
from work_flow.domain.memory import Proposal

ENTRIES = [
    {"id": "a", "text": "t", "source": "s", "created": "2026-12-01", "last_used": None, "hits": 4},
    {"id": "b", "text": "t", "source": "s", "created": "2026-12-10", "last_used": None, "hits": 0},
]


def test_no_command_means_no_rows_and_runs_nothing() -> None:
    calls: list[str] = []

    def run(command: str) -> str:
        calls.append(command)
        return "[]"

    assert memory_report(None, date(2026, 12, 12), 3, run) == []
    assert calls == []


def test_rows_for_entries_that_need_something() -> None:
    rows = memory_report("mem", date(2026, 12, 12), 3, lambda _: json.dumps(ENTRIES))

    assert rows == [ReportRow("a", Proposal.PROMOTE, "t")]
