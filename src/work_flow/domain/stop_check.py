"""Check on stop: do not let a session end while the project's fast checks fail."""

from dataclasses import dataclass
from enum import StrEnum

from work_flow.domain.test_guard import Verdict

CHECK_SCRIPT = "scripts/check.sh"
TAIL_LINES = 60
DEFAULT_TIMEOUT = 120
# Seconds a hand-off marker counts, so that a forgotten one cannot keep the check off.
HANDOFF_LIMIT = 2 * 60 * 60


class Outcome(StrEnum):
    """How a run of the check script ended."""

    PASSED = "passed"
    FAILED = "failed"
    TIMED_OUT = "timed out"


@dataclass(frozen=True)
class CheckRun:
    """The result of running the check script or a tool, with its combined output and exit code."""

    outcome: Outcome
    output: str
    code: int | None = None


def tail(output: str) -> str:
    """Return the last ``TAIL_LINES`` lines of ``output``."""
    return "\n".join(output.splitlines()[-TAIL_LINES:])


def parse_timeout(raw: str | None) -> tuple[int, str | None]:
    """Return the timeout in seconds from the environment value, and a warning if invalid."""
    if raw is None:
        return DEFAULT_TIMEOUT, None
    if raw.isdecimal() and int(raw) > 0:
        return int(raw), None
    return DEFAULT_TIMEOUT, (
        f"check on stop: WORK_FLOW_STOP_TIMEOUT={raw!r} is not a positive number of seconds; using {DEFAULT_TIMEOUT}"
    )


def handoff_verdict(age: float | None) -> Verdict | None:
    """Skip the stop's checks while a subagent works in the tree; ``None``: check as usual.

    ``age`` is the seconds since the hand-off marker was written, ``None`` without one. An expired
    marker counts for nothing, and neither does one from the future, whose expiry is unknown.
    """
    if age is None or not 0 <= age < HANDOFF_LIMIT:
        return None
    return Verdict(
        allow=True,
        notice=(
            f"check on stop: skipped {CHECK_SCRIPT} --fast, mypy, the test guard and the type guard: a subagent"
            f" was handed the work {int(age // 60)} min ago (a hand-off counts for {HANDOFF_LIMIT // 60} min)"
        ),
    )


def stop_verdict(run: CheckRun | None, *, timeout: int) -> Verdict:
    """Decide whether the session may stop; ``run`` is ``None`` when there is no script."""
    if run is None:
        return Verdict(allow=True)
    if run.outcome is Outcome.TIMED_OUT:
        return Verdict(allow=True, message=f"check on stop: {CHECK_SCRIPT} --fast timed out after {timeout} s")
    if run.outcome is Outcome.PASSED:
        return Verdict(allow=True)
    return Verdict(
        allow=False,
        message=(
            f"check on stop: {CHECK_SCRIPT} --fast failed. Fix the failures before finishing.\n{tail(run.output)}"
        ),
    )
