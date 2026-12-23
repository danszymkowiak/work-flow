import pytest

from work_flow.domain.type_guard import Snapshot, find
from work_flow.workflows.guard_tests import Reasons
from work_flow.workflows.guard_types import Changes, check_types_guard, guard_types_push, guard_types_stop

SNAPSHOT = Snapshot({}, {"a.py": "x = f()  # type: ignore[misc]\n"})
[FINDING] = find(SNAPSHOT)
REASON = f"{FINDING.key} the stub is wrong\n"


class Reader:
    def __init__(self, changes: Changes | None) -> None:
        self.result = changes

    def changes(self, project_dir: str, base: str, *, worktree: bool) -> Changes | None:
        assert not worktree
        return self.result


class Memory:
    def __init__(self) -> None:
        self.keys: frozenset[str] = frozenset()

    def reported(self, project_dir: str) -> frozenset[str]:
        return self.keys

    def record(self, project_dir: str, keys: frozenset[str]) -> None:
        self.keys |= keys


def changes(reasons: Reasons, *, based: bool = True) -> Changes:
    return Changes(SNAPSHOT, reasons, based=based)


def test_stop_blocks_once() -> None:
    memory = Memory()

    assert not guard_types_stop("/p", changes(Reasons()), memory).allow
    assert guard_types_stop("/p", changes(Reasons()), memory).allow


def test_stop_accepts_a_reason_not_yet_committed() -> None:
    assert guard_types_stop("/p", changes(Reasons(worktree=REASON)), Memory()).allow


def test_ci_needs_the_reason_committed() -> None:
    assert check_types_guard("/p", "main", Reader(changes(Reasons(worktree=REASON))))
    assert check_types_guard("/p", "main", Reader(changes(Reasons(committed=REASON)))) == ""


def test_an_old_reason_does_not_clear_a_new_finding() -> None:
    assert check_types_guard("/p", "main", Reader(changes(Reasons(committed=REASON, base=REASON))))


@pytest.mark.parametrize("reasons", [Reasons(committed=REASON, base=None), Reasons(committed=None)])
def test_an_unreadable_reasons_file_clears_nothing(reasons: Reasons) -> None:
    said = check_types_guard("/p", "main", Reader(changes(reasons)))

    assert said
    assert ("could not be read" in said) is (reasons.base is None)


@pytest.mark.parametrize("result", [None, changes(Reasons(), based=False)], ids=["no git", "no base"])
def test_ci_does_not_pass_without_a_base(result: Changes | None) -> None:
    assert check_types_guard("/p", "main", Reader(result)) is None


def test_push_shows_the_finding_with_its_reason() -> None:
    asked, warning = guard_types_push("/p", "main", Reader(changes(Reasons(committed=REASON))))

    assert asked is not None
    assert "the stub is wrong" in asked
    assert warning is None
    assert guard_types_push("/p", "main", Reader(None)) == (None, None)


def test_push_warns_when_the_base_is_missing() -> None:
    asked, warning = guard_types_push("/p", "main", Reader(changes(Reasons(), based=False)))

    assert asked is not None
    assert warning is not None
    assert "no main" in warning
