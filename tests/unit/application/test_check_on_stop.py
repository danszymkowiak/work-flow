from dataclasses import dataclass, field

from work_flow.application.check_on_stop import check_on_stop
from work_flow.domain.stop_check import CheckRun, Outcome


@dataclass
class FakeRunner:
    scripts: dict[str, CheckRun] = field(default_factory=dict)
    calls: list[tuple[str, str, int]] = field(default_factory=list)

    def exists(self, path: str) -> bool:
        return path in self.scripts

    def run(self, script: str, cwd: str, timeout: int) -> CheckRun:
        self.calls.append((script, cwd, timeout))
        return self.scripts[script]


def test_runs_the_project_check_script_with_the_timeout() -> None:
    runner = FakeRunner({"/p/scripts/check.sh": CheckRun(Outcome.PASSED, "")})

    assert check_on_stop("/p", 30, runner).allow
    assert runner.calls == [("/p/scripts/check.sh", "/p", 30)]


def test_failure_blocks() -> None:
    runner = FakeRunner({"/p/scripts/check.sh": CheckRun(Outcome.FAILED, "boom")})

    assert not check_on_stop("/p", 30, runner).allow


def test_missing_script_runs_nothing() -> None:
    runner = FakeRunner()

    assert check_on_stop("/p", 30, runner).allow
    assert runner.calls == []
