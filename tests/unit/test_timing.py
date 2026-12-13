"""The unit test time limit (tests/timing.py), run on throwaway test files with pytester."""

import pytest

SLOW = """
import time

import pytest


def test_slow():
    time.sleep(0.2)


@pytest.mark.integration
def test_slow_integration():
    time.sleep(0.2)


def test_fast():
    pass
"""


@pytest.fixture(autouse=True)
def not_in_ci(monkeypatch: pytest.MonkeyPatch) -> None:
    """These tests judge the limit itself, so they run as if locally, also in CI."""
    monkeypatch.delenv("CI", raising=False)


def run(pytester: pytest.Pytester, limit: str) -> pytest.RunResult:
    pytester.makepyfile(test_x=SLOW)
    pytester.makeini("[pytest]\nmarkers =\n    integration: slow by nature\n")
    return pytester.runpytest_inprocess(
        "-p", "tests.timing", "-p", "no:cacheprovider", "-o", f"unit_test_limit={limit}"
    )


def test_unit_test_over_the_limit_fails_and_says_to_rewrite_it(pytester: pytest.Pytester) -> None:
    result = run(pytester, "0.1")

    result.assert_outcomes(passed=2, failed=1)
    result.stdout.fnmatch_lines(["*test_slow*over the 0.1 s limit*rewrite*"])


def test_unit_tests_under_the_limit_pass(pytester: pytest.Pytester) -> None:
    run(pytester, "5").assert_outcomes(passed=3)


def test_the_limit_is_off_in_ci(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CI", "true")

    run(pytester, "0.1").assert_outcomes(passed=3)


def test_an_empty_ci_variable_keeps_the_limit(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CI", "")

    run(pytester, "0.1").assert_outcomes(passed=2, failed=1)
