import pytest

from work_flow.domain.python_tools import (
    MAX_STOP_BLOCKS,
    MYPY_ARGS,
    limit_blocks,
    mypy_arguments,
    mypy_verdict,
    ruff_feedback,
)
from work_flow.domain.stop_check import CheckRun, Outcome
from work_flow.domain.test_guard import Verdict


def failed(output: str, code: int = 1) -> CheckRun:
    return CheckRun(Outcome.FAILED, output, code)


@pytest.mark.parametrize(
    ("config", "changed", "expected"),
    [
        ("[tool.ruff]\n", ["a.py"], None),
        ('[tool.mypy]\nfiles = ["src"]\n', ["a.py"], MYPY_ARGS),
        ("[tool.mypy]\nstrict = true\n", ["b.py", "a.py"], (*MYPY_ARGS, "a.py", "b.py")),
        ("[tool.mypy]\nstrict = true\n", [], None),
    ],
)
def test_mypy_arguments(config: str, changed: list[str], expected: tuple[str, ...] | None) -> None:
    assert mypy_arguments({"pyproject.toml": config}, changed) == expected


def test_an_error_in_a_changed_file_blocks_and_leaves_the_others_out() -> None:
    verdict = mypy_verdict(failed("a.py:1: error: x\nb.py:2:3: error: y\na.py:1: note: z\n"), {"a.py"}, timeout=9)

    assert not verdict.allow
    assert verdict.message is not None
    assert "a.py:1: error: x" in verdict.message
    assert "b.py" not in verdict.message


def test_a_windows_path_matches_the_changed_file() -> None:
    assert not mypy_verdict(failed("src\\a.py:1: error: x\n"), {"src/a.py"}, timeout=9).allow


@pytest.mark.parametrize(("files", "more"), [(1, False), (5, False), (6, True)])
def test_errors_elsewhere_are_only_shown(files: int, more: bool) -> None:
    output = "".join(f"f{n}.py:1: error: x\n" for n in range(files))

    verdict = mypy_verdict(failed(output), {"a.py"}, timeout=9)

    assert verdict.allow
    assert verdict.notice is not None
    assert f"{files} errors" in verdict.notice
    assert ("and more" in verdict.notice) is more
    assert [n for n in range(files) if f"f{n}.py" in verdict.notice] == list(range(min(files, 5)))


@pytest.mark.parametrize(
    ("run", "said"),
    [
        (CheckRun(Outcome.TIMED_OUT, ""), "timed out after 9 s"),
        (failed("mypy: can't read file 'src'\n", 2), "can't read file"),
    ],
)
def test_a_mypy_that_could_not_check_is_reported_not_hidden(run: CheckRun, said: str) -> None:
    verdict = mypy_verdict(run, {"a.py"}, timeout=9)

    assert verdict.allow
    assert verdict.notice is not None
    assert said in verdict.notice


def test_passing_tools_are_silent() -> None:
    passed = CheckRun(Outcome.PASSED, "", 0)

    assert mypy_verdict(passed, {"a.py"}, timeout=9) == Verdict(allow=True)
    assert ruff_feedback(passed) == (None, None)


def test_ruff_findings_go_to_claude_and_failures_to_the_user() -> None:
    problems, notice = ruff_feedback(failed("a.py:1:1: B006"))
    assert problems is not None
    assert "B006" in problems
    assert notice is None

    for run, said in (
        (failed("bad config", 2), "bad config"),
        (failed("killed by a signal", -9), "killed by a signal"),
        (CheckRun(Outcome.TIMED_OUT, ""), "timed out"),
    ):
        problems, notice = ruff_feedback(run)
        assert problems is None
        assert notice is not None
        assert said in notice


def test_a_stop_is_let_through_after_the_last_allowed_block() -> None:
    blocked = Verdict(allow=False, message="why")

    assert limit_blocks(blocked, MAX_STOP_BLOCKS - 1) == blocked
    bounded = limit_blocks(blocked, MAX_STOP_BLOCKS)
    assert bounded.allow
    assert bounded.notice is not None
    assert "why" in bounded.notice
    assert limit_blocks(blocked, MAX_STOP_BLOCKS + 1) == bounded
    assert limit_blocks(Verdict(allow=True), MAX_STOP_BLOCKS) == Verdict(allow=True)
