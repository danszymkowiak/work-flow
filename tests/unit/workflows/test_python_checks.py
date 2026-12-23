"""The mypy, ruff and stop-limit use cases, with in-memory tools."""

from dataclasses import dataclass, field

import pytest

from work_flow.domain.stop_check import CheckRun, Outcome
from work_flow.domain.test_guard import Verdict
from work_flow.domain.type_guard import Snapshot
from work_flow.workflows.check_on_stop import bound_guard, bound_stop, check_types_on_stop
from work_flow.workflows.guard_tests import Reasons
from work_flow.workflows.guard_types import Changes
from work_flow.workflows.lint_edit import lint_edit

ELSEWHERE = CheckRun(Outcome.FAILED, "old.py:1: error: x\n", 1)
HERE = CheckRun(Outcome.FAILED, "a.py:1: error: x\n", 1)


@dataclass
class Tools:
    result: CheckRun | None = None
    files: dict[str, dict[str, str]] = field(
        default_factory=lambda: {"/p": {"mypy.ini": "[mypy]\nstrict = True\n", "ruff.toml": "line-length = 99\n"}}
    )
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def configs(self, folder: str) -> dict[str, str]:
        return self.files.get(folder.rstrip("/"), {})

    def mypy(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        self.calls.append(args)
        return self.result

    def ruff(self, project_dir: str, args: tuple[str, ...], timeout: int) -> CheckRun | None:
        self.calls.append(args)
        return self.result


@dataclass
class Memory:
    keys: frozenset[str] = frozenset()
    count: int = 0
    writable: bool = True

    def reported(self, project_dir: str) -> frozenset[str]:
        return self.keys

    def record(self, project_dir: str, keys: frozenset[str]) -> None:
        self.keys |= keys

    def stop_blocks(self, project_dir: str, session: str) -> int:
        return self.count

    def set_stop_blocks(self, project_dir: str, session: str, count: int) -> bool:
        if self.writable:
            self.count = count
        return self.writable


def changed(*paths: str) -> Changes:
    return Changes(Snapshot({}, dict.fromkeys(paths, "")), Reasons(), based=True)


def test_mypy_does_not_run_when_nothing_relevant_changed() -> None:
    tools = Tools(HERE)

    assert check_types_on_stop("/p", 9, changed(), tools, Memory()) == Verdict(allow=True)
    assert tools.calls == []


@pytest.mark.parametrize("tools", [Tools(HERE, files={}), Tools(None)], ids=["not configured", "not installed"])
def test_a_project_without_mypy_is_silent(tools: Tools) -> None:
    assert check_types_on_stop("/p", 9, changed("a.py"), tools, Memory()) == Verdict(allow=True)


def test_an_error_in_a_changed_file_blocks() -> None:
    assert not check_types_on_stop("/p", 9, changed("a.py"), Tools(HERE), Memory()).allow


def test_errors_elsewhere_are_shown_once() -> None:
    memory = Memory()

    first = check_types_on_stop("/p", 9, changed("a.py"), Tools(ELSEWHERE), memory)
    second = check_types_on_stop("/p", 9, changed("a.py"), Tools(ELSEWHERE), memory)

    assert first.notice is not None
    assert second == Verdict(allow=True)


BLOCKED = Verdict(allow=False, message="why")


def test_the_count_starts_over_in_a_new_turn_and_grows_within_one() -> None:
    memory = Memory(count=3)

    assert bound_stop(BLOCKED, "/p", "s", memory, active=False) == BLOCKED
    assert memory.count == 1
    assert bound_stop(BLOCKED, "/p", "s", memory, active=True) == BLOCKED
    assert memory.count == 2


def test_the_fourth_block_in_a_row_is_let_through() -> None:
    assert bound_stop(BLOCKED, "/p", "s", Memory(count=3), active=True).allow


def test_without_a_place_for_the_count_one_block_is_the_limit() -> None:
    memory = Memory(writable=False)

    assert not bound_stop(BLOCKED, "/p", "s", memory, active=False).allow
    assert bound_stop(BLOCKED, "/p", "s", memory, active=True).allow


def test_a_guard_that_cannot_remember_blocks_only_once() -> None:
    forgetful, memory = Memory(writable=False), Memory(count=3)

    assert not bound_guard(BLOCKED, "/p", "s", forgetful, active=False).allow
    assert bound_guard(BLOCKED, "/p", "s", forgetful, active=True).allow
    # Where it can, it blocks once per finding, however many stops were blocked before.
    assert bound_guard(BLOCKED, "/p", "s", memory, active=True) == BLOCKED
    assert memory.count == 3


def test_an_allowed_stop_is_not_counted() -> None:
    memory = Memory()

    assert bound_stop(Verdict(allow=True), "/p", "s", memory, active=True).allow
    assert memory.count == 0


FOUND = CheckRun(Outcome.FAILED, "a.py:1:1: B006", 1)


@pytest.mark.parametrize("folder", ["/p", "/p/pkg", "/p/pkg/sub"])
def test_ruff_runs_with_the_config_of_any_folder_above_the_file(folder: str) -> None:
    tools = Tools(FOUND, files={folder: {"ruff.toml": "line-length = 99\n"}})

    problems, _ = lint_edit("/p", "pkg/sub/a.py", tools)

    assert problems is not None
    assert tools.calls[0][-1] == "pkg/sub/a.py"


@pytest.mark.parametrize(
    ("path", "tools"),
    [("README.md", Tools(FOUND)), ("a.py", Tools(FOUND, files={})), ("a.py", Tools(None))],
    ids=["not python", "not configured", "not installed"],
)
def test_ruff_is_silent_where_it_does_not_apply(path: str, tools: Tools) -> None:
    assert lint_edit("/p", path, tools) == (None, None)
