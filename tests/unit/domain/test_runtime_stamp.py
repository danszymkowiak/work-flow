from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.runtime_stamp import STAMP_PATH, refresh_command, runtime_stamp, stamp_warning

REFRESH = "uv run scaffold.py runtime /p"

FILES = {"work_flow/__init__.py": b"x = 1\n", "work_flow/domain/a.py": b"y = 2\n"}


def test_warns_with_the_refresh_command_when_the_stamps_differ() -> None:
    warning = stamp_warning("old", "new", REFRESH)

    assert warning is not None
    assert ".claude/work-flow/lib" in warning
    assert "Keeping the runtime current" in warning
    assert f"`{REFRESH}`" in warning


def test_silent_when_the_stamps_are_equal() -> None:
    assert stamp_warning("abc", "abc", REFRESH) is None


def test_silent_when_the_project_has_no_stamp() -> None:
    assert stamp_warning(None, "abc", REFRESH) is None


def test_refresh_command_runs_the_plugins_scaffold_on_the_project() -> None:
    command = refresh_command("/plugins/work-flow", "/home/me/my project")

    assert command == (
        "uv run --python '>=3.13' --no-project "
        "/plugins/work-flow/skills/setup/scaffold.py runtime '/home/me/my project'"
    )


def test_stamp_lives_beside_the_runtime_not_inside_it() -> None:
    assert STAMP_PATH == ".claude/work-flow/lib/STAMP"


def test_stamp_changes_when_a_file_changes() -> None:
    assert runtime_stamp(FILES) != runtime_stamp({**FILES, "work_flow/domain/a.py": b"y = 3\n"})


def test_stamp_changes_when_a_file_is_renamed() -> None:
    renamed = {"work_flow/__init__.py": b"x = 1\n", "work_flow/domain/b.py": b"y = 2\n"}

    assert runtime_stamp(FILES) != runtime_stamp(renamed)


def test_stamp_changes_when_a_file_is_added() -> None:
    assert runtime_stamp(FILES) != runtime_stamp({**FILES, "work_flow/new.py": b""})


def test_stamp_ignores_bytecode() -> None:
    noisy = {
        **FILES,
        "work_flow/__pycache__/a.cpython-313.pyc": b"\x00",
        "work_flow/domain/stray.pyc": b"\x01",
    }

    assert runtime_stamp(noisy) == runtime_stamp(FILES)


def test_stamp_ignores_line_endings() -> None:
    crlf = {path: content.replace(b"\n", b"\r\n") for path, content in FILES.items()}

    assert runtime_stamp(crlf) == runtime_stamp(FILES)


def test_stamp_does_not_depend_on_the_order_files_were_read() -> None:
    assert runtime_stamp(dict(reversed(FILES.items()))) == runtime_stamp(FILES)


@given(st.dictionaries(st.text(min_size=1, max_size=20), st.binary(max_size=64), max_size=5))
def test_stamp_is_a_hex_digest(files: dict[str, bytes]) -> None:
    stamp = runtime_stamp(files)

    assert len(stamp) == 64
    assert int(stamp, 16) >= 0
