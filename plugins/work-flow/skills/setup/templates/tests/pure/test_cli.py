import pytest

from __PACKAGE__.entrypoints import cli


def test_no_arguments_succeeds() -> None:
    assert cli.run([], "1.2.3") == 0


def test_version_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.run(["--version"], "1.2.3")

    assert exit_info.value.code == 0
    assert "1.2.3" in capsys.readouterr().out
