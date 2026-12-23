"""pytest plugin: a unit test slower than ``unit_test_limit`` seconds fails (TASK-37).

Integration tests are exempt, and so is CI (the ``CI`` variable is set): the limit keeps
the local test loop fast, and CI may run larger Hypothesis budgets. A slow unit test is a
broken test: rewrite it with a faster fixture, a fake instead of real I/O, or a smaller
Hypothesis budget.
"""

import os
from collections.abc import Generator

import pytest

DEFAULT_LIMIT = "3.0"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addini("unit_test_limit", "seconds a unit test may take", default=DEFAULT_LIMIT)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    report = yield
    limit = float(item.config.getini("unit_test_limit"))
    if os.environ.get("CI"):
        return report
    slow = report.when == "call" and report.passed and call.duration > limit
    if slow and item.get_closest_marker("integration") is None:
        report.outcome = "failed"
        report.longrepr = (
            f"{item.nodeid} took {call.duration:.2f} s, over the {limit} s limit for a unit "
            "test: rewrite it (faster fixture, a fake instead of real I/O, a smaller "
            "Hypothesis budget)"
        )
    return report
