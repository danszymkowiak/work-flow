"""Check on stop: do not let a session end while the project's fast checks fail."""

from dataclasses import dataclass
from enum import StrEnum

from work_flow.domain.test_guard import Verdict

CHECK_SCRIPT = "scripts/check.sh"
TAIL_LINES = 60
DEFAULT_TIMEOUT = 120


class Outcome(StrEnum):
    """How a run of the check script ended."""

    PASSED = "passed"
    FAILED = "failed"
    TIMED_OUT = "timed out"


@dataclass(frozen=True)
class CheckRun:
    """The result of running the check script, with its combined output."""

    outcome: Outcome
    output: str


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
        f"check on stop: WORK_FLOW_STOP_TIMEOUT={raw!r} is not a positive number of seconds; "
        f"using {DEFAULT_TIMEOUT}"
    )


def stop_verdict(run: CheckRun | None, *, timeout: int) -> Verdict:
    """Decide whether the session may stop; ``run`` is ``None`` when there is no script."""
    if run is None:
        return Verdict(allow=True, message=f"check on stop: no {CHECK_SCRIPT}; not checked")
    if run.outcome is Outcome.TIMED_OUT:
        return Verdict(
            allow=True, message=f"check on stop: {CHECK_SCRIPT} --fast timed out after {timeout} s"
        )
    if run.outcome is Outcome.PASSED:
        return Verdict(allow=True)
    return Verdict(
        allow=False,
        message=(
            f"check on stop: {CHECK_SCRIPT} --fast failed. Fix the failures before finishing.\n"
            f"{tail(run.output)}"
        ),
    )
