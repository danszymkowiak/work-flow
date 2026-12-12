from pathlib import Path

import pytest

from work_flow.entrypoints import cli


def make_context(files: dict[str, str], env: dict[str, str] | None = None) -> cli.Context:
    def read_optional(path: Path) -> str | None:
        return files.get(str(path))

    return cli.Context(
        env=env or {},
        home=Path("/home/u"),
        read_text=files.__getitem__,
        read_optional=read_optional,
    )


def test_no_arguments_succeeds() -> None:
    assert cli.run([], "1.2.3", make_context({})) == 0


def test_version_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.run(["--version"], "1.2.3", make_context({}))

    assert exit_info.value.code == 0
    assert "1.2.3" in capsys.readouterr().out


def test_denylist_defaults_to_home_file(capsys: pytest.CaptureFixture[str]) -> None:
    context = make_context({"/home/u/.qkit-denylist": "acme\n", "a.py": "x = 'ACME'\n"})

    assert cli.run(["denylist-check", "a.py"], "1", context) == 1
    assert "a.py:1: denied term 'acme'" in capsys.readouterr().err


def test_denylist_env_overrides_path() -> None:
    context = make_context(
        {"/etc/list": "beta\n", "a.py": "beta\n"}, env={"QKIT_DENYLIST": "/etc/list"}
    )

    assert cli.run(["denylist-check", "a.py"], "1", context) == 1
