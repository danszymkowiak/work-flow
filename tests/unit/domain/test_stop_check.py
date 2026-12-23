import pytest
from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.stop_check import (
    HANDOFF_LIMIT,
    TAIL_LINES,
    CheckRun,
    Outcome,
    handoff_verdict,
    parse_timeout,
    stop_verdict,
    tail,
)
from work_flow.domain.test_guard import Verdict


def test_no_script_allows_silently() -> None:
    assert stop_verdict(None, timeout=120) == Verdict(allow=True)


def test_passing_check_allows_silently() -> None:
    verdict = stop_verdict(CheckRun(Outcome.PASSED, "ok"), timeout=120)

    assert verdict.allow
    assert verdict.message is None


def test_timeout_allows_with_a_note() -> None:
    verdict = stop_verdict(CheckRun(Outcome.TIMED_OUT, ""), timeout=5)

    assert verdict.allow
    assert verdict.message is not None
    assert "5 s" in verdict.message


def test_failure_blocks_with_the_tail_of_the_output() -> None:
    output = "\n".join(f"line {n}" for n in range(100))

    verdict = stop_verdict(CheckRun(Outcome.FAILED, output), timeout=120)

    assert not verdict.allow
    assert verdict.message is not None
    assert "line 99" in verdict.message
    assert "line 39" not in verdict.message
    assert "line 40" in verdict.message


@given(st.lists(st.text(alphabet="ab", max_size=3), max_size=150))
def test_tail_keeps_at_most_the_last_lines(lines: list[str]) -> None:
    text = "\n".join(lines)

    assert len(tail(text).splitlines()) <= TAIL_LINES
    assert tail(text) == "\n".join(text.splitlines()[-TAIL_LINES:])


@pytest.mark.parametrize("raw", ["\u00b2", "\u2460"])
def test_parse_timeout_warns_on_digits_int_cannot_read(raw: str) -> None:
    seconds, warning = parse_timeout(raw)

    assert seconds == 120
    assert warning is not None


def test_parse_timeout() -> None:
    assert parse_timeout(None) == (120, None)
    assert parse_timeout("30") == (30, None)
    seconds, warning = parse_timeout("soon")
    assert seconds == 120
    assert warning is not None
    assert parse_timeout("0")[1] is not None


def test_one_second_is_a_valid_timeout() -> None:
    assert parse_timeout("1") == (1, None)


@pytest.mark.parametrize("age", [0.0, 60.0, HANDOFF_LIMIT - 1.0])
def test_a_fresh_handoff_allows_with_one_line_saying_nothing_was_checked(age: float) -> None:
    verdict = handoff_verdict(age)

    assert verdict is not None
    assert verdict.allow
    assert verdict.notice is not None
    assert "skipped" in verdict.notice
    for skipped in ("scripts/check.sh --fast", "mypy", "test guard", "type guard"):
        assert skipped in verdict.notice, skipped
    assert "\n" not in verdict.notice


@pytest.mark.parametrize("age", [None, float(HANDOFF_LIMIT), HANDOFF_LIMIT * 100.0, -1.0])
def test_a_missing_expired_or_future_handoff_skips_nothing(age: float | None) -> None:
    assert handoff_verdict(age) is None
