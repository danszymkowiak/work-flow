from work_flow.application.check_decisions import check_decisions
from work_flow.domain.decision_check import Branch


class FakeReader:
    def __init__(self, branch: Branch | None) -> None:
        self.result = branch
        self.asked: list[tuple[str, str]] = []

    def branch(self, root: str, base: str) -> Branch | None:
        self.asked.append((root, base))
        return self.result


def test_checks_the_branch_against_its_base() -> None:
    reader = FakeReader(Branch(None, None, ("requirements.txt",), "x"))

    assert check_decisions("/r", "origin/main", reader) != ()
    assert reader.asked == [("/r", "origin/main")]


def test_unreadable_branch_is_none() -> None:
    assert check_decisions("/r", "main", FakeReader(None)) is None
