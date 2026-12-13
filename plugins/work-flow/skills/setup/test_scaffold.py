"""Tests for scaffold.py: run with python -m unittest (make skills)."""

import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import scaffold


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


if __name__ == "__main__":
    unittest.main()
