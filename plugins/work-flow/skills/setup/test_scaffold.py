"""Tests for scaffold.py: run with python -m unittest (make skills)."""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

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

    def test_xdist_and_unit_test_limit(self) -> None:
        self.run_files()

        assert '"-n", "8"' in self.text("pyproject.toml")
        assert "tests.timing" in self.text("tests/conftest.py")
        assert (self.dest / "tests" / "timing.py").is_file()

    def test_never_overwrites_and_lists_what_it_skipped(self) -> None:
        self.dest.mkdir(parents=True)
        (self.dest / "Makefile").write_text("mine\n", encoding="utf-8")

        out = self.run_files()

        assert self.text("Makefile") == "mine\n"
        assert "skipped (exists): Makefile" in out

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
