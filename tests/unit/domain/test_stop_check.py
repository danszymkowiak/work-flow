import pytest
from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.stop_check import (
    TAIL_LINES,
    CheckRun,
    Outcome,
    parse_timeout,
    stop_verdict,
    tail,
)


def test_no_script_allows_with_a_note() -> None:
    verdict = stop_verdict(None, timeout=120)

    assert verdict.allow
    assert verdict.message is not None
    assert "check.sh" in verdict.message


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
