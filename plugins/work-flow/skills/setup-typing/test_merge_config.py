import contextlib
import io
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

import merge_config
from ruamel.yaml import YAML

PYPROJECT = """\
[project]
name = "x"
requires-python = ">=3.13"
dependencies = ["pydantic>=2"]

[tool.ruff]
line-length = 100  # ours

[tool.ruff.lint]
# why these
select = [
    "E",
    "TID",  # tidy
]

[tool.mypy]
python_version = "3.13"
warn_unreachable = true  # stricter than the standard
"""
HOOKS = """\
# our hooks
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-yaml  # keep
"""


class MergeConfigTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dest = Path(folder.name)
        self.write("pyproject.toml", PYPROJECT)

    def write(self, name: str, text: str) -> None:
        (self.dest / name).write_text(text, encoding="utf-8")

    def read(self, name: str) -> str:
        return (self.dest / name).read_text(encoding="utf-8")

    def run_merge(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = merge_config.main([str(self.dest), *args])
        return code, out.getvalue()

    def test_without_apply_the_diff_is_shown_and_nothing_written(self) -> None:
        code, out = self.run_merge()

        assert code == 0
        assert "+strict = true" in out
        assert "nothing written" in out
        assert [p.name for p in self.dest.iterdir()] == ["pyproject.toml"]
        assert self.read("pyproject.toml") == PYPROJECT

    def test_apply_adds_what_is_missing_and_keeps_every_line(self) -> None:
        self.run_merge("--apply")

        text = self.read("pyproject.toml")
        kept = [line for line in PYPROJECT.splitlines() if line.strip()]
        assert [line for line in kept if line not in text.splitlines()] == []
        tool = tomllib.loads(text)["tool"]
        assert tool["mypy"]["strict"] is True
        assert tool["mypy"]["disallow_any_explicit"] is True
        assert tool["mypy"]["enable_error_code"] == ["ignore-without-code"]
        assert tool["mypy"]["plugins"] == ["pydantic.mypy"]
        lint = tool["ruff"]["lint"]
        assert lint["select"] == ["E", "TID", "ANN401", "PGH003", "TC002", "TC004", "TC005"]
        assert set(lint["flake8-tidy-imports"]["banned-api"]) == {"typing.cast", "typing_extensions.cast"}
        assert lint["future-annotations"] is True
        assert (self.dest / "semgrep" / "python-standards.yml").is_file()
        assert (self.dest / "scripts" / "type_guard.py").is_file()

    def test_a_second_run_changes_nothing(self) -> None:
        self.write(".pre-commit-config.yaml", HOOKS)
        self.run_merge("--apply")
        before = {p: p.read_bytes() for p in self.dest.rglob("*") if p.is_file()}

        _, out = self.run_merge("--apply")

        assert out == "nothing to add\n"
        assert {p: p.read_bytes() for p in self.dest.rglob("*") if p.is_file()} == before

    def test_ruff_accepts_the_merged_settings(self) -> None:
        self.run_merge("--apply")
        self.write("a.py", "from typing import cast\n\nX = cast(int, 1)\n")

        result = subprocess.run(
            [sys.executable, "-m", "ruff", "check", "--no-cache", "--output-format", "concise", "a.py"],
            cwd=self.dest,
            capture_output=True,
            text=True,
            check=False,
        )

        assert result.returncode == 1, result.stderr
        assert "TID251" in result.stdout

    def test_another_value_is_a_conflict_and_stays(self) -> None:
        self.write("pyproject.toml", '[tool.mypy]\nstrict = false\n[tool.ruff.lint]\nignore = ["ANN"]\n')

        _, out = self.run_merge("--apply")

        assert "conflict, not changed: tool.mypy.strict is" in out
        assert "tool.ruff.lint.ignore switches ANN401 off" in out
        tool = tomllib.loads(self.read("pyproject.toml"))["tool"]
        assert tool["mypy"]["strict"] is False
        assert "TID251" in tool["ruff"]["lint"]["extend-select"]

    def test_settings_in_other_files_are_left_to_the_user(self) -> None:
        self.write("pyproject.toml", '[project]\nname = "x"\n')
        self.write("mypy.ini", "[mypy]\nstrict = True\n")
        self.write("ruff.toml", "line-length = 90\n")

        _, out = self.run_merge("--apply")

        assert "mypy reads mypy.ini" in out
        assert "ruff reads ruff.toml" in out
        assert "mypy" not in tomllib.loads(self.read("pyproject.toml")).get("tool", {})

    def test_select_all_needs_no_codes(self) -> None:
        self.write("pyproject.toml", '[tool.ruff.lint]\nselect = ["ALL"]\n')

        self.run_merge("--apply")

        assert tomllib.loads(self.read("pyproject.toml"))["tool"]["ruff"]["lint"]["select"] == ["ALL"]

    def test_hooks_are_added_and_the_rest_of_the_file_kept(self) -> None:
        classic = "repos:\n-   repo: https://x.invalid/y\n    rev: v1\n    hooks:\n    -   id: check-yaml"
        for text in (HOOKS, classic):
            with self.subTest(text=text):
                self.write(".pre-commit-config.yaml", text)
                self.run_merge("--apply")

                merged = self.read(".pre-commit-config.yaml")
                assert merged.startswith(text)
                [_, added] = YAML(typ="safe").load(merged)["repos"]
                assert [hook["id"] for hook in added["hooks"]] == ["ruff-check", "python-standards"]

    def test_hooks_go_before_a_later_top_level_key(self) -> None:
        self.write(".pre-commit-config.yaml", HOOKS + "ci:\n  skip: [x]\n")

        self.run_merge("--apply")

        document = YAML(typ="safe").load(self.read(".pre-commit-config.yaml"))
        assert len(document["repos"]) == 2
        assert document["ci"] == {"skip": ["x"]}

    def test_a_one_line_repos_list_is_left_to_the_user(self) -> None:
        self.write(".pre-commit-config.yaml", "repos: []\n")

        _, out = self.run_merge("--apply")

        assert "add these hooks by hand" in out
        assert self.read(".pre-commit-config.yaml") == "repos: []\n"

    def test_a_ruff_hook_already_there_is_not_added_twice(self) -> None:
        hook = "{id: ruff-check, name: r, entry: ruff, language: system}"
        self.write(".pre-commit-config.yaml", f"{HOOKS}  - repo: local\n    hooks:\n      - {hook}\n")

        self.run_merge("--apply")

        merged = self.read(".pre-commit-config.yaml")
        assert merged.count("id: ruff-check") == 1
        assert "id: python-standards" in merged

    def test_a_changed_copy_of_the_rules_is_left_alone(self) -> None:
        (self.dest / "semgrep").mkdir()
        self.write("semgrep/python-standards.yml", "rules: []\n")

        _, out = self.run_merge("--apply")

        assert "semgrep/python-standards.yml exists and differs" in out
        assert self.read("semgrep/python-standards.yml") == "rules: []\n"

    def test_a_file_that_cannot_be_extended_safely_is_left_alone(self) -> None:
        for text in (
            '[tool.ruff]\nlint.select = ["E"]\nlint.ignore = ["E501"]\nline-length = 100\n',
            '[tool.ruff.lint]\nselect = [\n    "E",\n    "B"\n    # trailing\n]\n',
            '[tool]\nruff.line-length = 100\nmypy.files = ["src"]\n',
            '[tool]\nruff = {lint = {select = ["E"]}}\n',
        ):
            with self.subTest(text=text):
                self.write("pyproject.toml", text)

                _, out = self.run_merge("--apply")

                after = self.read("pyproject.toml")
                if after != text:  # merged after all: then nothing may be lost
                    assert merge_config._keeps(tomllib.loads(text), tomllib.loads(after))
                    assert "typing.cast" in str(tomllib.loads(after)["tool"]["ruff"]["lint"]["flake8-tidy-imports"])
                else:
                    assert "add the settings by hand" in out

    def test_windows_newlines_are_kept(self) -> None:
        for name, text in (("pyproject.toml", PYPROJECT), (".pre-commit-config.yaml", HOOKS)):
            (self.dest / name).write_bytes(text.replace("\n", "\r\n").encode())

        self.run_merge("--apply")

        for name in ("pyproject.toml", ".pre-commit-config.yaml"):
            data = (self.dest / name).read_bytes()
            assert data.count(b"\n") == data.count(b"\r\n") > 10, name

    def test_the_pydantic_plugin_needs_pydantic_as_a_dependency(self) -> None:
        self.write("pyproject.toml", PYPROJECT.replace("pydantic>=2", "httpx"))
        self.run_merge("--apply")

        _, out = self.run_merge("--apply")

        assert out == "nothing to add\n"
        assert "plugins" not in tomllib.loads(self.read("pyproject.toml"))["tool"]["mypy"]

    def test_the_added_files_pass_the_merged_ruff_settings(self) -> None:
        self.write("pyproject.toml", '[tool.ruff.lint]\nselect = ["E", "F", "I"]\n')
        self.run_merge("--apply")
        (self.dest / ".claude").mkdir()
        self.write(".claude/bad.py", "import os\n")

        result = subprocess.run(
            [sys.executable, "-m", "ruff", "check", "--no-cache", "."],
            cwd=self.dest,
            capture_output=True,
            text=True,
            check=False,
        )

        assert result.returncode == 0, result.stdout
        assert (self.dest / ".semgrepignore").is_file()

    def test_without_a_pyproject_it_fails(self) -> None:
        (self.dest / "pyproject.toml").unlink()

        assert self.run_merge()[0] == 2


if __name__ == "__main__":
    unittest.main()
