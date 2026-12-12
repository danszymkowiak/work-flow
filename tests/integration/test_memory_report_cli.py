import json
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from work_flow import bootstrap
from work_flow.entrypoints import cli

pytestmark = pytest.mark.integration

ENTRIES = [
    {
        "id": "hot",
        "text": "run make check",
        "source": "feedback",
        "created": "2026-11-01",
        "last_used": "2026-12-11",
        "hits": 3,
    },
    {
        "id": "stale",
        "text": "old fact",
        "source": "project",
        "created": "2026-01-01",
        "last_used": "2026-08-01",
        "hits": 0,
    },
    {
        "id": "aging",
        "text": "check me",
        "source": "project",
        "created": "2026-11-01",
        "last_used": "2026-12-01",
        "hits": 1,
    },
    {
        "id": "fresh",
        "text": "new",
        "source": "user",
        "created": "2026-12-10",
        "last_used": None,
        "hits": 0,
    },
]


def run(env: dict[str, str]) -> int:
    context = replace(bootstrap.build_context(), env=env, today=lambda: date(2026, 12, 12))
    return cli.run(["memory-report"], "test", context)


def test_fake_memory_command_yields_one_row_per_proposal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    dump = tmp_path / "memory.json"
    dump.write_text(json.dumps(ENTRIES))

    printer = f"{sys.executable} -c 'import sys; print(open(sys.argv[1]).read())'"

    assert run({"WORK_FLOW_MEMORY_CMD": f"{printer} {dump}"}) == 0

    out = capsys.readouterr().out
    assert "| hot | promote |" in out
    assert "| stale | expire |" in out
    assert "| aging | re-check |" in out
    assert "fresh" not in out


def test_unset_command_prints_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    assert run({}) == 0
    assert capsys.readouterr().out == ""


def test_failing_command_fails_loudly(capsys: pytest.CaptureFixture[str]) -> None:
    assert run({"WORK_FLOW_MEMORY_CMD": "echo broken >&2; exit 3"}) == 2
    assert "exited with 3: broken" in capsys.readouterr().err


def test_malformed_output_fails_loudly(capsys: pytest.CaptureFixture[str]) -> None:
    assert run({"WORK_FLOW_MEMORY_CMD": "echo '{\"id\": 1}'"}) == 2
    assert "must be a JSON list" in capsys.readouterr().err
