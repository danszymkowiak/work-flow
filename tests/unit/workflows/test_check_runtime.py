import pytest

from tests.fakes import FakeFilesystem
from work_flow.workflows.check_runtime import RuntimeCheckError, check_runtime

RUNTIME = {"work_flow/__init__.py": b"x = 1\n"}
STAMPED = {"/p/.claude/work-flow/lib/STAMP": "anything\n"}
UNSTAMPED: dict[str, str] = {}


def files(project: dict[str, bytes]) -> FakeFilesystem:
    return FakeFilesystem({"/plugin/lib": RUNTIME, "/p/.claude/work-flow/lib": project})


def test_warns_with_the_refresh_command_when_the_project_copy_differs() -> None:
    warning = check_runtime("/p", "/plugin", files({"work_flow/__init__.py": b"x = 2\n"}).read_tree, STAMPED.get)

    assert warning is not None
    assert "/plugin/skills/setup/scaffold.py runtime /p" in warning


def test_silent_when_the_project_copy_matches_whatever_the_stamp_says() -> None:
    assert check_runtime("/p", "/plugin", files(RUNTIME).read_tree, STAMPED.get) is None


def test_silent_without_reading_any_runtime_when_the_project_has_no_stamp() -> None:
    reads: list[tuple[str, str]] = []

    def read_tree(root: str, under: str) -> dict[str, bytes]:
        reads.append((root, under))
        return RUNTIME

    assert check_runtime("/p", "/plugin", read_tree, UNSTAMPED.get) is None
    assert reads == []


def test_skipped_when_the_plugin_runtime_is_the_projects_own_copy() -> None:
    reads: list[tuple[str, str]] = []

    def read_tree(root: str, under: str) -> dict[str, bytes]:
        reads.append((root, under))
        return {}

    assert check_runtime("/p", "/p/.claude/work-flow/", read_tree, STAMPED.get) is None
    assert reads == []


def test_a_plugin_without_a_runtime_is_a_check_failure_not_a_warning() -> None:
    empty = FakeFilesystem({"/p/.claude/work-flow/lib": RUNTIME})

    with pytest.raises(RuntimeCheckError, match="/plugin/lib/work_flow"):
        check_runtime("/p", "/plugin", empty.read_tree, STAMPED.get)
