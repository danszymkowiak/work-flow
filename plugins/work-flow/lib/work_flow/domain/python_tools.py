"""Judge ruff and mypy runs for the hooks, and decide when a failing stop is let through."""

import hashlib
import re
from collections.abc import Collection, Mapping

from work_flow.domain.stop_check import CheckRun, Outcome, tail
from work_flow.domain.test_guard import Verdict
from work_flow.domain.tool_config import read_mypy

MAX_STOP_BLOCKS = 3
# An import is often added one edit before the code that uses it; lint and CI still report it.
RUFF_ARGS = ("check", "--no-fix", "--quiet", "--force-exclude", "--ignore", "F401", "--output-format", "concise")
MYPY_ARGS = (
    "--no-pretty",
    "--no-color-output",
    "--no-error-summary",
    "--hide-error-context",
    "--hide-absolute-path",
    "--hide-error-end",
)
_ERROR = re.compile(r"^(?P<path>.+?):\d+(?::\d+)?: error: ")
_RUFF_FOUND = 1  # ruff exits 2 when it could not run


def mypy_arguments(configs: Mapping[str, str], changed: Collection[str]) -> tuple[str, ...] | None:
    """Return mypy's arguments, or ``None`` when the project has not configured mypy.

    A project that does not say what to check gets its changed files checked.
    """
    config = read_mypy(configs)
    if config is None:
        return None
    if any(config.options.get(name) for name in ("files", "packages", "modules")):
        return MYPY_ARGS
    return (*MYPY_ARGS, *sorted(changed)) if changed else None


def mypy_verdict(run: CheckRun, changed: Collection[str], *, timeout: int) -> Verdict:
    """Block on errors in changed files; errors elsewhere are only shown to the user."""
    if run.outcome is Outcome.PASSED:
        return Verdict(allow=True)
    if run.outcome is Outcome.TIMED_OUT:
        return Verdict(allow=True, notice=f"check on stop: mypy timed out after {timeout} s; types not checked")
    errors = [
        (match["path"].replace("\\", "/"), line) for line in run.output.splitlines() if (match := _ERROR.match(line))
    ]
    if not errors:
        return Verdict(allow=True, notice=f"check on stop: mypy could not run; types not checked\n{tail(run.output)}")
    ours = [line for path, line in errors if path in changed]
    if ours:
        lines = tail("\n".join(ours))
        return Verdict(
            allow=False,
            message=(
                "check on stop: mypy reports errors in the files you changed. Fix the types before"
                f" finishing; do not add an ignore or loosen the config.\n{lines}"
            ),
        )
    files = sorted({path for path, _ in errors})
    return Verdict(
        allow=True,
        notice=(
            f"check on stop: mypy reports {len(errors)} errors in files this branch did not change: "
            f"{', '.join(files[:5])}{' and more' if len(files) > 5 else ''}"  # noqa: PLR2004
        ),
    )


def notice_key(notice: str) -> str:
    """Return the identity of a notice, so it is shown only once."""
    return hashlib.sha256(f"stop\0{notice}".encode()).hexdigest()


def ruff_feedback(run: CheckRun) -> tuple[str | None, str | None]:
    """Return what to tell Claude about the edited file, and what to tell the user."""
    if run.outcome is Outcome.PASSED:
        return None, None
    if run.outcome is Outcome.FAILED and run.code == _RUFF_FOUND:
        return f"ruff check found problems in the file you edited:\n{tail(run.output)}", None
    return None, f"work-flow: ruff could not check the edited file ({run.outcome})\n{tail(run.output)}".strip()


def limit_blocks(verdict: Verdict, blocks: int) -> Verdict:
    """Let a stop through once it was blocked ``MAX_STOP_BLOCKS`` times in a row."""
    if verdict.allow or blocks < MAX_STOP_BLOCKS:
        return verdict
    notice = f"check on stop: still failing after repeated tries, so Claude may stop.\n{verdict.message}"
    return Verdict(allow=True, notice=notice)
