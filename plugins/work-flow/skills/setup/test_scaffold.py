"""Tests for scaffold.py: run with python -m unittest (make skills)."""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import scaffold

from work_flow.domain.runtime_stamp import runtime_stamp

LIB = ".claude/work-flow/lib"


def tree(lib: Path) -> dict[str, bytes]:
    """The runtime below ``lib``, keyed as the stamp expects, without bytecode."""
    return {
        p.relative_to(lib).as_posix(): p.read_bytes()
        for p in (lib / "work_flow").rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }


class ScaffoldTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dest = Path(tempfile.mkdtemp()) / "repo"

    def run_files(self, *extra: str) -> str:
        out = io.StringIO()
        args = ["files", str(self.dest), "--project", "my-tool", "--description", "Does x."]
        args += ["--author", "A", "--email", "a@example.invalid", *extra]
        with redirect_stdout(out):
            assert scaffold.main(args) == 0
        return out.getvalue()

    def text(self, path: str) -> str:
        return (self.dest / path).read_text(encoding="utf-8")

    def test_fills_every_placeholder(self) -> None:
        self.run_files()

        for path in self.dest.rglob("*"):
            if path.is_file() and ".claude/work-flow/lib" not in path.as_posix():
                assert "__" + "PROJECT__" not in path.read_text(encoding="utf-8"), path
                assert "__PYTHON__" not in path.read_text(encoding="utf-8"), path
        assert (self.dest / "src" / "my_tool" / "wiring.py").is_file()
        assert 'description = "Does x"' in self.text("pyproject.toml")
        assert (self.dest / ".gitignore").is_file()
        assert (self.dest / ".semgrepignore").is_file()

    def test_python_version_defaults_to_3_14_and_can_be_chosen(self) -> None:
        self.run_files("--python", "3.13")

        assert self.text(".python-version").strip() == "3.13"
        assert 'requires-python = ">=3.13"' in self.text("pyproject.toml")
        assert 'python_version = "3.13"' in self.text("pyproject.toml")

    def test_github_ci_by_default(self) -> None:
        self.run_files()

        assert (self.dest / ".github" / "workflows" / "ci.yml").is_file()
        assert not (self.dest / "bitbucket-pipelines.yml").exists()
        assert "GitHub Actions" in self.text("docs/decisions/0006-continuous-integration.md")

    def test_bitbucket_ci(self) -> None:
        self.run_files("--ci", "bitbucket", "--python", "3.13")

        assert not (self.dest / ".github").exists()
        assert "python3.13-bookworm" in self.text("bitbucket-pipelines.yml")
        assert "Bitbucket" in self.text("docs/decisions/0006-continuous-integration.md")

    def test_license_is_optional(self) -> None:
        self.run_files("--no-license")

        assert not (self.dest / "LICENSE").exists()
        assert "license" not in self.text("pyproject.toml").lower()

    def test_license_by_default(self) -> None:
        self.run_files()

        assert (self.dest / "LICENSE").is_file()
        assert 'license = "Apache-2.0"\n' in self.text("pyproject.toml")

    def test_marketplace_url_or_no_marketplace_entry(self) -> None:
        self.run_files()
        settings = json.loads(self.text(".claude/settings.json"))
        assert "extraKnownMarketplaces" not in settings
        assert settings["enabledPlugins"] == {"work-flow@work-flow": True}

        self.dest = self.dest.parent / "other"
        self.run_files("--marketplace", "https://git.example/me/work-flow.git")
        source = json.loads(self.text(".claude/settings.json"))["extraKnownMarketplaces"]
        assert source["work-flow"]["source"]["url"] == "https://git.example/me/work-flow.git"

    def test_copies_the_work_flow_runtime_and_keeps_the_check_script_executable(self) -> None:
        self.run_files()

        assert (self.dest / ".claude/work-flow/lib/work_flow/wiring.py").is_file()
        assert (self.dest / "scripts" / "check.sh").stat().st_mode & 0o100
        assert "\r\n" not in self.text("Makefile")

    def test_writes_the_runtime_stamp_beside_the_runtime(self) -> None:
        self.run_files()

        stamp = self.text(".claude/work-flow/lib/STAMP")
        assert stamp == runtime_stamp(tree(self.dest / LIB)) + "\n"
        assert not (self.dest / ".claude/work-flow/lib/work_flow/STAMP").exists()

    def run_runtime(self, dest: Path) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out):
            code = scaffold.main(["runtime", str(dest)])
        return code, out.getvalue()

    def test_runtime_replaces_the_copy_and_rewrites_the_stamp_and_nothing_else(self) -> None:
        self.run_files()
        fresh = self.text(f"{LIB}/STAMP")
        (self.dest / "README.md").unlink()
        (self.dest / LIB / "work_flow" / "__init__.py").write_text("# edited by hand\n")
        (self.dest / LIB / "work_flow" / "stale.py").write_text("")
        (self.dest / LIB / "STAMP").write_text("stale\n")

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert tree(self.dest / LIB) == tree(scaffold.RUNTIME.parent)
        assert self.text(f"{LIB}/STAMP") == fresh
        assert not (self.dest / "README.md").exists()

    def test_runtime_into_a_missing_folder_fails(self) -> None:
        code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "not found" in out
        assert not self.dest.exists()

    def plugin_runtime(self, path: Path) -> None:
        """Make ``runtime`` copy from ``path`` for this test."""
        patcher = mock.patch.object(scaffold, "RUNTIME", path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def unreadable_plugin_runtime(self) -> None:
        """A plugin runtime with one file nobody can read, so the copy fails partway."""
        if os.geteuid() == 0:
            self.skipTest("root reads any file")
        source = Path(tempfile.mkdtemp()) / "work_flow"
        shutil.copytree(scaffold.RUNTIME, source, ignore=shutil.ignore_patterns("__pycache__"))
        locked = source / "wiring.py"
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o644)
        self.plugin_runtime(source)

    def installed(self) -> tuple[dict[str, bytes], str, list[str]]:
        lib = self.dest / LIB
        return tree(lib), self.text(f"{LIB}/STAMP"), sorted(p.name for p in lib.iterdir())

    def test_runtime_with_the_plugin_runtime_missing_fails_and_changes_nothing(self) -> None:
        self.run_files()
        (self.dest / LIB / "STAMP").write_text("older\n")
        before = self.installed()
        self.plugin_runtime(Path(tempfile.mkdtemp()) / "missing" / "work_flow")

        code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "missing" in out
        assert "not found" in out
        assert self.installed() == before

    def test_a_copy_failing_midway_keeps_the_old_copy_and_stamp_and_leaves_no_temp_folder(self) -> None:
        self.run_files()
        (self.dest / LIB / "work_flow" / "__init__.py").write_text("# the old copy\n")
        (self.dest / LIB / "STAMP").write_text("older\n")
        before = self.installed()
        self.unreadable_plugin_runtime()

        code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "error" in out
        assert self.installed() == before
        assert before[2] == ["STAMP", "work_flow"]

    def test_runtime_clears_a_temp_folder_an_earlier_run_left_behind(self) -> None:
        self.run_files()
        (self.dest / LIB / ".work_flow.new" / "work_flow").mkdir(parents=True)
        (self.dest / LIB / ".work_flow.new" / "work_flow" / "half.py").write_text("")

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert tree(self.dest / LIB) == tree(scaffold.RUNTIME.parent)
        assert sorted(p.name for p in (self.dest / LIB).iterdir()) == ["STAMP", "work_flow"]

    def test_an_old_copy_an_earlier_run_set_aside_is_put_back_if_the_copy_fails(self) -> None:
        self.run_files()
        (self.dest / LIB / "work_flow" / "__init__.py").write_text("# the old copy\n")
        before = self.installed()
        (self.dest / LIB / "work_flow").rename(self.dest / LIB / ".work_flow.old")
        self.unreadable_plugin_runtime()

        code, _ = self.run_runtime(self.dest)

        assert code == 1
        assert self.installed() == before

    def old_copy_and_failure(self) -> tuple[dict[str, bytes], str, list[str]]:
        self.run_files()
        (self.dest / LIB / "work_flow" / "__init__.py").write_text("# the old copy\n")
        (self.dest / LIB / "STAMP").write_text("older\n")
        return self.installed()

    def test_a_stamp_that_cannot_be_replaced_puts_the_old_copy_back(self) -> None:
        before = self.old_copy_and_failure()

        with mock.patch.object(scaffold.os, "replace", side_effect=OSError("disk full")):
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "disk full" in out
        assert "left as they were" in out
        assert self.installed() == before

    def test_a_new_copy_that_cannot_be_moved_in_puts_the_old_copy_back(self) -> None:
        before = self.old_copy_and_failure()
        rename = Path.rename

        def busy(path: Path, target: Path) -> Path:
            if path.parent.name == ".work_flow.new":
                raise OSError("busy")
            return rename(path, target)

        with mock.patch.object(Path, "rename", busy):
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "busy" in out
        assert self.installed() == before

    def test_a_failed_copy_that_cannot_be_deleted_still_gets_the_old_copy_back(self) -> None:
        before = self.old_copy_and_failure()

        with (
            mock.patch.object(scaffold.os, "replace", side_effect=OSError("disk full")),
            mock.patch.object(scaffold.shutil, "rmtree", side_effect=OSError("in use")),
        ):
            code, out = self.run_runtime(self.dest)

        lib = self.dest / LIB
        assert code == 1
        assert tree(lib) == before[0]
        assert self.text(f"{LIB}/STAMP") == before[1]
        assert not (lib / ".work_flow.old").exists()
        assert f"{lib / '.work_flow.failed'}" in out
        assert f"{lib / '.work_flow.new'}" in out

    def failed_copy_left_behind(self) -> mock._patch:
        """A non-empty ``.work_flow.failed`` an earlier run could not delete, and still cannot."""
        (self.dest / LIB / ".work_flow.failed").mkdir(parents=True)
        (self.dest / LIB / ".work_flow.failed" / "locked.py").write_text("")
        rmtree = shutil.rmtree

        def in_use(path: str | Path, *args: object, **kwargs: object) -> None:
            if Path(path).name.startswith(".work_flow.failed"):
                raise OSError("in use")
            rmtree(path, *args, **kwargs)  # type: ignore[arg-type]

        return mock.patch.object(scaffold.shutil, "rmtree", in_use)

    def test_a_failed_copy_left_behind_cannot_stop_the_old_copy_being_put_back(self) -> None:
        before = self.old_copy_and_failure()
        lib = self.dest / LIB

        with (
            self.failed_copy_left_behind(),
            mock.patch.object(scaffold.os, "replace", side_effect=OSError("disk full")),
        ):
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "disk full" in out
        assert "left as they were" in out
        assert tree(lib) == before[0]
        assert self.text(f"{LIB}/STAMP") == before[1]
        assert not (lib / ".work_flow.old").exists()

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert tree(lib) == tree(scaffold.RUNTIME.parent)
        assert sorted(p.name for p in lib.iterdir()) == ["STAMP", "work_flow"]

    def test_a_failed_copy_left_behind_cannot_stop_a_failed_first_install_being_undone(self) -> None:
        lib = self.dest / LIB

        with (
            self.failed_copy_left_behind(),
            mock.patch.object(scaffold.os, "replace", side_effect=OSError("disk full")),
        ):
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "disk full" in out
        assert "left as they were" in out
        assert not (lib / "work_flow").exists()
        assert not (lib / "STAMP").exists()

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert sorted(p.name for p in lib.iterdir()) == ["STAMP", "work_flow"]

    def test_a_first_install_that_cannot_be_set_aside_says_the_copy_is_unstamped(self) -> None:
        lib = self.dest / LIB
        lib.mkdir(parents=True)
        rename = Path.rename

        def stuck(path: Path, target: Path) -> Path:
            if path == lib / "work_flow":
                raise OSError("stuck")
            return rename(path, target)

        with (
            mock.patch.object(scaffold.os, "replace", side_effect=OSError("disk full")),
            mock.patch.object(Path, "rename", stuck),
        ):
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "disk full" in out
        assert "stuck" in out
        assert "unstamped" in out
        assert "left as they were" not in out
        assert not (lib / "STAMP").exists()

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert tree(lib) == tree(scaffold.RUNTIME.parent)
        assert sorted(p.name for p in lib.iterdir()) == ["STAMP", "work_flow"]

    def test_only_the_names_a_failed_rollback_leaves_are_swept(self) -> None:
        self.run_files()
        lib = self.dest / LIB
        for name in (".work_flow.failed", ".work_flow.failed.2", ".work_flow.failed-keep", ".work_flow.failed.x"):
            (lib / name).mkdir()
            (lib / name / "half.py").write_text("")
        (lib / ".work_flow.failed.3").write_text("a file, not a set-aside copy\n")

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert sorted(p.name for p in lib.iterdir()) == [
            ".work_flow.failed-keep",
            ".work_flow.failed.3",
            ".work_flow.failed.x",
            "STAMP",
            "work_flow",
        ]

    def committed_copy_with_a_stale_old_copy(self) -> tuple[Path, dict[str, bytes], str]:
        """A committed copy (STAMP matches it) beside a stale ``.work_flow.old`` holding ``locked.py``."""
        self.run_files()
        lib = self.dest / LIB
        shutil.copytree(lib / "work_flow", lib / ".work_flow.old")
        (lib / ".work_flow.old" / "locked.py").write_text("")
        (lib / "work_flow" / "stale.py").write_text("")  # so the update has something to replace
        (lib / "STAMP").write_text(runtime_stamp(tree(lib)) + "\n")  # the copy was committed
        return lib, tree(lib), self.text(f"{LIB}/STAMP")

    def locked(self) -> mock._patch:
        """``rmtree`` fails on the stale copy under whatever name it is moved to."""
        rmtree = shutil.rmtree

        def in_use(path: str | Path, *args: object, **kwargs: object) -> None:
            if (Path(path) / "locked.py").exists():
                raise OSError("in use")
            rmtree(path, *args, **kwargs)  # type: ignore[arg-type]

        return mock.patch.object(scaffold.shutil, "rmtree", in_use)

    def unrenamable_old_copy(self) -> mock._patch:
        rename = Path.rename

        def stuck(path: Path, target: Path) -> Path:
            if path.name == ".work_flow.old":
                raise OSError("stuck")
            return rename(path, target)

        return mock.patch.object(Path, "rename", stuck)

    def test_a_stale_old_copy_that_cannot_be_deleted_does_not_stop_the_update(self) -> None:
        lib, _, _ = self.committed_copy_with_a_stale_old_copy()

        with self.locked():
            code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert (lib / ".work_flow.failed" / "locked.py").exists()
        assert "could not delete" in out
        assert tree(lib) == tree(scaffold.RUNTIME.parent)
        assert self.text(f"{LIB}/STAMP") == runtime_stamp(tree(scaffold.RUNTIME.parent)) + "\n"

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert sorted(p.name for p in lib.iterdir()) == ["STAMP", "work_flow"]

    def test_a_stale_old_copy_that_cannot_be_renamed_is_deleted_instead(self) -> None:
        lib, _, _ = self.committed_copy_with_a_stale_old_copy()

        with self.unrenamable_old_copy():
            code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert tree(lib) == tree(scaffold.RUNTIME.parent)
        assert sorted(p.name for p in lib.iterdir()) == ["STAMP", "work_flow"]

    def test_a_stale_old_copy_that_can_be_neither_renamed_nor_deleted_leaves_the_copy_and_says_so(self) -> None:
        lib, before, stamp = self.committed_copy_with_a_stale_old_copy()

        with self.locked(), self.unrenamable_old_copy():
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert (tree(lib), self.text(f"{LIB}/STAMP")) == (before, stamp)
        assert f"could not delete {lib / '.work_flow.old'}" in out
        assert "delete it by hand" in out
        assert "left as they were" in out
        assert "could not be put back" not in out

    def test_an_old_copy_that_cannot_be_put_back_is_named_for_the_next_run(self) -> None:
        before = self.old_copy_and_failure()
        lib = self.dest / LIB
        rename = Path.rename

        def stuck(path: Path, target: Path) -> Path:
            if path.name == ".work_flow.old":
                raise OSError("stuck")
            return rename(path, target)

        with (
            mock.patch.object(scaffold.os, "replace", side_effect=OSError("disk full")),
            mock.patch.object(Path, "rename", stuck),
        ):
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "disk full" in out
        assert "stuck" in out
        assert f"could not be put back; it is in {lib / '.work_flow.old'}" in out
        assert "left as they were" not in out

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert sorted(p.name for p in lib.iterdir()) == ["STAMP", "work_flow"]
        assert tree(lib) == tree(scaffold.RUNTIME.parent) != before[0]

    def test_an_interrupt_stays_an_interrupt_when_the_old_copy_cannot_be_put_back(self) -> None:
        before = self.old_copy_and_failure()
        lib = self.dest / LIB
        rename = Path.rename

        def stuck(path: Path, target: Path) -> Path:
            if path.name == ".work_flow.old":
                raise OSError("stuck")
            return rename(path, target)

        with (
            mock.patch.object(scaffold.os, "replace", side_effect=KeyboardInterrupt),
            mock.patch.object(Path, "rename", stuck),
        ):
            try:
                self.run_runtime(self.dest)
            except KeyboardInterrupt:
                pass
            else:
                self.fail("the interrupt became an ordinary failure")

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert sorted(p.name for p in lib.iterdir()) == ["STAMP", "work_flow"]
        assert tree(lib) == tree(scaffold.RUNTIME.parent) != before[0]

    def interrupted_swap(self, stamp_matches: str) -> tuple[dict[str, bytes], dict[str, bytes]]:
        """Both the copy and the one set aside are present, as after a run killed mid-swap."""
        self.run_files()
        lib = self.dest / LIB
        shutil.copytree(lib / "work_flow", lib / ".work_flow.old")
        (lib / ".work_flow.old" / "__init__.py").write_text("# the old copy\n")
        (lib / ".work_flow.failed").mkdir()
        (lib / ".work_flow.failed" / "half.py").write_text("")  # a rename cannot replace a non-empty folder
        old = {
            "work_flow/" + p.relative_to(lib / ".work_flow.old").as_posix(): p.read_bytes()
            for p in (lib / ".work_flow.old").rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        }
        current = tree(lib)
        (lib / "STAMP").write_text(runtime_stamp(current if stamp_matches == "copy" else old) + "\n")
        self.unreadable_plugin_runtime()  # so the run stops right after clearing the leftovers
        return current, old

    def test_an_interrupted_swap_whose_stamp_matches_the_copy_keeps_the_copy(self) -> None:
        current, _ = self.interrupted_swap(stamp_matches="copy")

        self.run_runtime(self.dest)

        assert tree(self.dest / LIB) == current
        assert sorted(p.name for p in (self.dest / LIB).iterdir()) == ["STAMP", "work_flow"]

    def test_an_interrupted_swap_whose_stamp_matches_the_old_copy_puts_it_back(self) -> None:
        _, old = self.interrupted_swap(stamp_matches="old")

        self.run_runtime(self.dest)

        assert tree(self.dest / LIB) == old
        assert sorted(p.name for p in (self.dest / LIB).iterdir()) == ["STAMP", "work_flow"]

    def test_an_earlier_runs_old_copy_that_cannot_be_put_back_is_named(self) -> None:
        self.interrupted_swap(stamp_matches="old")
        lib = self.dest / LIB
        rename = Path.rename

        def stuck(path: Path, target: Path) -> Path:
            if path.name == ".work_flow.old":
                raise OSError("stuck")
            return rename(path, target)

        with mock.patch.object(Path, "rename", stuck):
            code, out = self.run_runtime(self.dest)

        assert code == 1
        assert "earlier run's old copy could not be put back" in out
        assert f"it is in {lib / '.work_flow.old'}" in out
        assert "left as they were" not in out
        assert (lib / ".work_flow.old").is_dir()

    def test_a_leftover_temp_folder_with_read_only_parts_is_still_cleared(self) -> None:
        self.run_files()
        stuck = self.dest / LIB / ".work_flow.new" / "work_flow" / "sub"
        stuck.mkdir(parents=True)
        (stuck / "half.py").write_text("")
        (stuck / "half.py").chmod(0o444)
        stuck.chmod(0o555)

        code, out = self.run_runtime(self.dest)

        assert code == 0, out
        assert sorted(p.name for p in (self.dest / LIB).iterdir()) == ["STAMP", "work_flow"]

    def test_files_without_the_plugin_runtime_writes_the_templates_and_says_the_runtime_is_missing(self) -> None:
        self.plugin_runtime(Path(tempfile.mkdtemp()) / "missing" / "work_flow")
        out = io.StringIO()
        args = ["files", str(self.dest), "--project", "p", "--description", "P.", "--author", "A", "--email", "a@b.c"]
        with redirect_stdout(out):
            code = scaffold.main(args)

        assert code == 1
        assert (self.dest / "Makefile").is_file()
        assert not (self.dest / LIB).exists()
        assert "runtime not installed" in out.getvalue()

    def test_refreshing_the_runtime_rewrites_a_stale_stamp(self) -> None:
        self.run_files()
        fresh = self.text(".claude/work-flow/lib/STAMP")
        (self.dest / ".claude/work-flow/lib/STAMP").write_text("stale\n")
        shutil.rmtree(self.dest / ".claude/work-flow/lib/work_flow")

        self.run_files()

        assert self.text(".claude/work-flow/lib/STAMP") == fresh

    def test_a_kept_runtime_keeps_its_stamp(self) -> None:
        self.run_files()
        (self.dest / ".claude/work-flow/lib/STAMP").write_text("older\n")

        self.run_files()

        assert self.text(".claude/work-flow/lib/STAMP") == "older\n"

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_gitignore_keeps_the_runtime_and_still_ignores_a_top_level_lib(self) -> None:
        self.run_files()
        # The developer's own git config (global excludes) must not decide this.
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "init", "-q", str(self.dest)], check=True, env=env)  # noqa: S603, S607

        def ignored(path: str) -> bool:
            result = subprocess.run(  # noqa: S603 - fixed command in a test
                ["git", "-C", str(self.dest), "check-ignore", "-q", path],  # noqa: S607
                check=False,
                env=env,
            )
            assert result.returncode in (0, 1), result
            return result.returncode == 0

        assert not ignored(".claude/work-flow/lib/work_flow/wiring.py")
        assert not ignored(".claude/work-flow/lib/STAMP")
        assert ignored("lib/x.py")

    def test_no_xdist_by_default_and_unit_test_limit(self) -> None:
        self.run_files()

        assert '"-n"' not in self.text("pyproject.toml")
        assert (self.dest / "tests" / "pure" / "test_cli.py").is_file()
        assert "tests.timing" in self.text("tests/conftest.py")
        assert (self.dest / "tests" / "timing.py").is_file()

    def test_never_overwrites_and_lists_what_it_skipped(self) -> None:
        self.dest.mkdir(parents=True)
        (self.dest / "Makefile").write_text("mine\n", encoding="utf-8")

        out = self.run_files()

        assert self.text("Makefile") == "mine\n"
        assert "skipped (exists): Makefile" in out

    def skipped(self, out: str) -> tuple[list[str], list[str]]:
        """The skipped paths of a run: those reported without a remark, and those reported as differing."""
        lines = [line.removeprefix("  skipped (exists): ") for line in out.splitlines() if "skipped (exists)" in line]
        differs = " (differs from its template "
        return [p for p in lines if " (" not in p], [p.split(differs)[0] for p in lines if differs in p]

    def test_an_existing_file_that_differs_from_its_template_is_reported_apart_from_one_that_matches(self) -> None:
        self.run_files()
        old = self.text("Makefile").replace("scripts/semgrep.sh", "uv run semgrep")
        assert old != self.text("Makefile")
        (self.dest / "Makefile").write_text(old, encoding="utf-8")

        out = self.run_files()

        same, differing = self.skipped(out)
        assert differing == ["Makefile"]
        assert ".pre-commit-config.yaml" in same
        assert f"(differs from its template {scaffold.TEMPLATES / 'Makefile'})" in out
        assert self.text("Makefile") == old

    def test_every_written_file_is_listed_so_a_rerun_shows_what_it_brought_back(self) -> None:
        self.run_files()
        adr = "docs/decisions/0002-licensing-and-dco.md"
        (self.dest / adr).unlink()

        out = self.run_files()

        assert [line for line in out.splitlines() if "wrote: " in line] == [f"  wrote: {adr}"]

    def test_a_renamed_template_and_a_ci_file_that_differ_are_reported_with_their_source(self) -> None:
        self.run_files()
        for path in (".gitignore", ".github/workflows/ci.yml"):
            (self.dest / path).write_text("mine\n", encoding="utf-8")

        out = self.run_files()

        assert self.skipped(out)[1] == [".gitignore", ".github/workflows/ci.yml"]
        assert str(scaffold.TEMPLATES / "gitignore") in out
        assert str(scaffold.CI / "github" / ".github" / "workflows" / "ci.yml") in out

    def test_values_filled_in_by_an_earlier_run_are_no_difference(self) -> None:
        # The date and uv's version change by themselves; the rest is whatever the rerun was given.
        with mock.patch.object(scaffold, "uv_build_requirement", return_value="uv_build>=0.1.0,<0.2.0"):
            self.run_files("--python", "3.13", "--marketplace", "https://git.example/me/work-flow.git")
        for adr in (self.dest / "docs" / "decisions").glob("0*.md"):
            text = adr.read_text(encoding="utf-8")
            dated = re.sub(r"(\*\*Date:\*\*) \S+", r"\1 2020-01-31", text)
            assert dated != text, adr
            adr.write_text(dated, encoding="utf-8")

        out = self.run_files("--description", "Does y.", "--author", "B", "--email", "b@example.invalid")

        assert self.skipped(out)[1] == []
        assert "pyproject.toml" in self.skipped(out)[0]

    def test_line_endings_are_no_difference(self) -> None:
        self.run_files()
        crlf = (self.dest / "Makefile").read_bytes().replace(b"\n", b"\r\n")
        (self.dest / "Makefile").write_bytes(crlf)

        assert self.skipped(self.run_files())[1] == []

    def test_a_target_that_cannot_be_read_is_reported_as_not_compared(self) -> None:
        (self.dest / "Makefile").mkdir(parents=True)

        out = self.run_files()

        assert "skipped (exists): Makefile (not compared with its template: " in out
        assert self.skipped(out)[1] == []

    @unittest.skipUnless(os.name == "posix", "the sandbox binds /dev/null, a POSIX device")
    def test_a_sandbox_placeholder_is_listed_as_blocked_not_skipped(self) -> None:
        # Claude Code's sandbox binds an empty character device over .mcp.json and
        # .claude/settings.json; a link to /dev/null stats the same way.
        (self.dest / ".claude").mkdir(parents=True)
        (self.dest / ".claude" / "settings.json").symlink_to(os.devnull)

        out = self.run_files()

        assert "blocked by the sandbox: .claude/settings.json" in out
        assert "skipped (exists): .claude/settings.json" not in out

    def test_a_target_with_real_content_is_still_skipped(self) -> None:
        (self.dest / ".claude").mkdir(parents=True)
        (self.dest / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")

        out = self.run_files()

        assert "skipped (exists): .claude/settings.json" in out
        assert "blocked by the sandbox" not in out

    def test_quotes_in_values_are_refused_before_writing_anything(self) -> None:
        args = ["files", str(self.dest), "--project", "x", "--description", 'A "fast" tool']
        with redirect_stdout(io.StringIO()) as out:
            assert scaffold.main([*args, "--author", "A", "--email", "e"]) == 2

        assert "--description" in out.getvalue()
        assert not self.dest.exists()

    def test_backlog_dod_is_added_once(self) -> None:
        config = self.dest / "backlog" / "config.yml"
        config.parent.mkdir(parents=True)
        config.write_text('project_name: "x"\n', encoding="utf-8")

        assert scaffold.main(["backlog-dod", str(self.dest)]) == 0
        assert scaffold.main(["backlog-dod", str(self.dest)]) == 0

        text = config.read_text(encoding="utf-8")
        assert text.count("definition_of_done:") == 1
        assert '"make check passes"' in text

    def test_backlog_dod_without_backlog_fails(self) -> None:
        with redirect_stdout(io.StringIO()):
            assert scaffold.main(["backlog-dod", str(self.dest)]) == 1


class PlainCopyLayoutTest(unittest.TestCase):
    """`work-flow sync` puts skills in .claude/skills and the runtime in .claude/work-flow/lib."""

    def setUp(self) -> None:
        self.repo = Path(tempfile.mkdtemp()) / "repo"
        here = Path(scaffold.__file__).resolve().parent
        shutil.copytree(here, self.repo / ".claude/skills/setup", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(scaffold.RUNTIME, self.repo / LIB / "work_flow", ignore=shutil.ignore_patterns("__pycache__"))
        (self.repo / LIB / "STAMP").write_text("from an earlier setup\n")

    def scaffold(self, *args: str) -> subprocess.CompletedProcess[str]:
        script = self.repo / ".claude/skills/setup/scaffold.py"
        return subprocess.run(  # noqa: S603 - fixed command in a test
            [sys.executable, "-I", "-S", str(script), *args], capture_output=True, text=True, check=False
        )

    def test_files_copies_the_runtime_found_in_work_flow_lib(self) -> None:
        dest = self.repo.parent / "new"
        result = self.scaffold("files", str(dest), "--project", "p", "--description", "P.", "--ci", "none")

        assert result.returncode == 0, result.stderr
        assert tree(dest / LIB) == tree(self.repo / LIB)
        assert (dest / LIB / "STAMP").read_text() == runtime_stamp(tree(self.repo / LIB)) + "\n"

    def test_backlog_dod_runs(self) -> None:
        (self.repo / "backlog").mkdir()
        (self.repo / "backlog" / "config.yml").write_text("project_name: p\n")

        result = self.scaffold("backlog-dod", str(self.repo))

        assert result.returncode == 0, result.stderr
        assert "definition_of_done:" in (self.repo / "backlog" / "config.yml").read_text()

    def test_runtime_leaves_the_folder_it_runs_from_in_place(self) -> None:
        before = tree(self.repo / LIB)

        result = self.scaffold("runtime", str(self.repo))

        assert result.returncode == 0, result.stderr
        assert "already" in result.stdout
        assert tree(self.repo / LIB) == before
        assert (self.repo / LIB / "STAMP").read_text() == "from an earlier setup\n"


if __name__ == "__main__":
    unittest.main()
