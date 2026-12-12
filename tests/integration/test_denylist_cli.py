from pathlib import Path

import pytest

from work_flow.adapters import filesystem
from work_flow.entrypoints import cli

pytestmark = pytest.mark.integration


def run_check(tmp_path: Path, files: list[str], denylist: str | None) -> int:
    listing = tmp_path / "denylist"
    if denylist is not None:
        listing.write_text(denylist)
    context = cli.Context(
        env={"QKIT_DENYLIST": str(listing)},
        home=tmp_path,
        read_text=filesystem.read_text_lossy,
        read_optional=filesystem.read_text_if_exists,
    )
    return cli.run(["denylist-check", *files], "test", context)


def test_match_fails_with_file_and_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "notes.md"
    target.write_text("ok\nmentions Acme Corp\n")

    assert run_check(tmp_path, [str(target)], "acme\n") == 1
    assert f"{target}:2: denied term 'acme'" in capsys.readouterr().err


def test_clean_file_passes(tmp_path: Path) -> None:
    target = tmp_path / "notes.md"
    target.write_text("nothing to see\n")

    assert run_check(tmp_path, [str(target)], "acme\n") == 0


def test_binary_file_is_scanned_without_crashing(tmp_path: Path) -> None:
    target = tmp_path / "blob.bin"
    target.write_bytes(b"\xff\xfe acme \x00")

    assert run_check(tmp_path, [str(target)], "acme\n") == 1


def test_missing_denylist_passes_with_warning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "notes.md"
    target.write_text("acme\n")

    assert run_check(tmp_path, [str(target)], None) == 0
    assert "warning: no denylist found" in capsys.readouterr().err
