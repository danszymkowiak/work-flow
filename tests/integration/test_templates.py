import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

from work_flow.domain.runtime_stamp import STAMP_PATH, runtime_stamp
from work_flow.io.filesystem import LocalFilesystem
from work_flow.io.process import find_bash

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]
SETUP = ROOT / "plugins" / "work-flow" / "skills" / "setup"
TEMPLATES = SETUP / "templates"


def yaml_frontmatter(path: Path) -> dict[str, object]:
    text = path.read_text()
    assert text.startswith("---\n"), f"{path} has no frontmatter"
    document = yaml.safe_load(text.split("---\n", 2)[1])
    assert isinstance(document, dict)
    return document


@pytest.mark.parametrize("name", ["pipelines.md", "tests.md"])
def test_rules_have_a_paths_list(name: str) -> None:
    paths = yaml_frontmatter(TEMPLATES / ".claude" / "rules" / name)["paths"]

    assert isinstance(paths, list)
    assert paths
    assert all(isinstance(p, str) for p in paths)


def test_settings_template_parses_and_keeps_auto_memory_on_for_debrief() -> None:
    settings = json.loads((TEMPLATES / ".claude" / "settings.json").read_text())

    assert settings["autoMemoryEnabled"] is True
    assert "work-flow@work-flow" in settings["enabledPlugins"]


@pytest.mark.parametrize("path", sorted(SETUP.rglob("*.yml")), ids=str)
def test_yaml_templates_parse(path: Path) -> None:
    assert yaml.safe_load(path.read_text()) is not None


def test_check_script_passes_shellcheck() -> None:
    shellcheck = shutil.which("shellcheck")
    assert shellcheck is not None, "shellcheck-py is a dev dependency"

    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [shellcheck, str(TEMPLATES / "scripts/check.sh")],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout


def test_pyproject_template_has_the_import_contracts_and_test_rules() -> None:
    text = (TEMPLATES / "pyproject.toml.tmpl").read_text()
    document = tomllib.loads(text)

    contracts = document["tool"]["importlinter"]["contracts"]
    assert {c["type"] for c in contracts} == {"layers", "forbidden", "independence"}


@pytest.mark.parametrize("path", [ROOT / "pyproject.toml", TEMPLATES / "pyproject.toml.tmpl"], ids=["here", "template"])
def test_pytest_is_strict_about_markers_and_starts_no_workers_by_default(path: Path) -> None:
    addopts = tomllib.loads(path.read_text())["tool"]["pytest"]["ini_options"]["addopts"]

    assert "--strict-markers" in addopts
    assert "-n" not in addopts


@pytest.mark.parametrize("path", [ROOT / "pyproject.toml", TEMPLATES / "pyproject.toml.tmpl"], ids=["here", "template"])
def test_the_typing_standards_are_configured(path: Path) -> None:
    tool = tomllib.loads(path.read_text())["tool"]

    assert tool["mypy"]["strict"] is tool["mypy"]["disallow_any_explicit"] is True
    assert "ignore-without-code" in tool["mypy"]["enable_error_code"]
    assert {"ANN401", "PGH003", "TID251"} <= set(tool["ruff"]["lint"]["select"])
    assert "typing.cast" in tool["ruff"]["lint"]["flake8-tidy-imports"]["banned-api"]


def test_the_template_does_not_enforce_line_length() -> None:
    lint = tomllib.loads((TEMPLATES / "pyproject.toml.tmpl").read_text())["tool"]["ruff"]["lint"]

    assert "E501" in lint["ignore"]


def test_this_repository_has_testmon_random_order_and_workers_for_the_integration_tests() -> None:
    dev = tomllib.loads((ROOT / "pyproject.toml").read_text())["dependency-groups"]["dev"]

    assert {"pytest-testmon", "pytest-randomly", "pytest-xdist"} <= {re.split(r"[<>=]", d)[0] for d in dev}


@pytest.mark.parametrize("root", [ROOT, TEMPLATES], ids=["here", "template"])
def test_commit_runs_the_affected_tests_and_push_the_full_unit_suite(root: Path) -> None:
    config = yaml.safe_load((root / ".pre-commit-config.yaml").read_text())
    hooks = {h["id"]: h for repo in config["repos"] for h in repo["hooks"]}
    affected, full = hooks["test-affected"], hooks["test-unit"]

    assert config["default_install_hook_types"] == ["pre-commit", "pre-push"]
    assert config["default_stages"] == ["pre-commit"]
    assert (affected["entry"], affected.get("stages", ["pre-commit"])) == ("make test-affected", ["pre-commit"])
    assert (full["entry"], full["stages"]) == ("make test-unit", ["pre-push"])
    # Not filtered by file type: pre-commit leaves deleted files out of the list it filters.
    assert affected["always_run"] is full["always_run"] is True
    assert "types" not in affected
    # pre-commit-hooks' own manifest puts some hooks at push too, and it beats default_stages.
    remote = [h for repo in config["repos"] if repo["repo"] != "local" for h in repo["hooks"]]
    assert remote
    assert all(h["stages"] == ["pre-commit"] for h in remote)
    at_push = [i for i, h in hooks.items() if "pre-push" in h.get("stages", config["default_stages"])]
    assert at_push == ["test-unit"]
    assert affected["pass_filenames"] is full["pass_filenames"] is False

    makefile = (root / "Makefile").read_text()
    recipe = makefile.split("\ntest-affected:\n", 1)[1].split("\n\n", 1)[0]
    # Without --testmon-forceselect, -m switches testmon's selection off and every test runs.
    for option in ('-m "not integration"', "--testmon ", "--testmon-forceselect"):
        assert option in recipe, option


@pytest.mark.parametrize("path", [ROOT / ".gitignore", TEMPLATES / "gitignore"], ids=["here", "template"])
def test_testmon_data_is_ignored(path: Path) -> None:
    assert ".testmondata*" in path.read_text().splitlines()


def test_pyproject_template_keeps_io_clock_and_randomness_out_of_the_core() -> None:
    document = tomllib.loads((TEMPLATES / "pyproject.toml.tmpl").read_text())
    [core, light] = [c for c in document["tool"]["importlinter"]["contracts"] if c["type"] == "forbidden"]

    assert core["source_modules"] == ["__PACKAGE__.domain", "__PACKAGE__.workflows"]
    assert core["forbidden_modules"] == [
        "asyncio", "ftplib", "http", "io", "os", "pathlib", "random", "secrets", "shutil",
        "smtplib", "socket", "sqlite3", "ssl", "subprocess", "tempfile", "time", "urllib", "uuid",
    ]  # fmt: skip
    assert light["source_modules"] == ["__PACKAGE__.domain"]
    assert {"pydantic", "pandera", "polars", "pandas"} <= set(light["forbidden_modules"])


def test_one_template_source() -> None:
    old = {p.relative_to(ROOT / "templates") for p in (ROOT / "templates").rglob("*")}

    assert old == {Path("README.md")}
    assert "skills/setup" in (ROOT / "templates" / "README.md").read_text()


SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "sample_repo"
LIB = Path(__file__).resolve().parents[2] / "plugins" / "work-flow" / "lib"


def run_backlog_lint(repo: Path, lib: Path | None) -> subprocess.CompletedProcess[str]:
    script = repo / "scripts" / "backlog_lint.py"
    script.parent.mkdir(exist_ok=True)
    shutil.copy(TEMPLATES / "scripts" / "backlog_lint.py", script)
    env = {k: v for k, v in os.environ.items() if k != "WORK_FLOW_LIB"}
    if lib is not None:
        env["WORK_FLOW_LIB"] = str(lib)
    return subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, "-I", "-S", str(script)],
        capture_output=True,
        text=True,
        env=env,
        cwd=repo.parent,
        check=False,
    )


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    return Path(shutil.copytree(SAMPLE, tmp_path / "sample"))


def test_backlog_lint_flags_the_planted_task_in_the_sample_repo(sample: Path) -> None:
    result = run_backlog_lint(sample, LIB)

    assert result.returncode == 1
    assert result.stderr.splitlines() == [
        "backlog/tasks/task-3 - Load-items-from-a-CSV-file.md: TASK-3 is In Progress without acceptance criteria"
    ]


def test_backlog_lint_passes_once_the_task_has_criteria(sample: Path) -> None:
    [task] = sample.glob("backlog/tasks/task-3 - *.md")
    with task.open("a") as file:
        file.write("\n## Acceptance Criteria\n<!-- AC:BEGIN -->\n- [ ] #1 x\n<!-- AC:END -->\n")

    assert run_backlog_lint(sample, LIB).returncode == 0


def test_backlog_lint_finds_the_plain_copy_install(sample: Path) -> None:
    shutil.copytree(LIB, sample / ".claude" / "work-flow" / "lib")

    assert run_backlog_lint(sample, None).returncode == 1


def test_backlog_lint_without_work_flow_exits_2(sample: Path) -> None:
    result = run_backlog_lint(sample, None)

    assert result.returncode == 2
    assert "WORK_FLOW_LIB" in result.stderr


@pytest.fixture
def scaffolded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A freshly scaffolded project in a new git repository, with nothing staged."""
    # The developer's own git config (signing, hooks, global excludes) must not decide this.
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    project = tmp_path / "project"
    args = ["--project", "p", "--description", "P.", "--author", "A", "--email", "a@x.invalid"]
    subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, str(SETUP / "scaffold.py"), "files", str(project), *args],
        check=True,
        capture_output=True,
    )
    git(project, "init", "-q")
    return project


def git(repo: Path, *args: str) -> None:
    command = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo), *args]
    subprocess.run(command, check=True)  # noqa: S603 - fixed command in a test


def fake_uv(bin_dir: Path, *command: str) -> dict[str, str]:
    """Stands in for uv, so a test needs no network: `uv run X ARGS` runs `COMMAND ARGS`.

    Returns the environment (without WORK_FLOW_LIB) with the fake first on PATH.
    """
    bin_dir.mkdir()
    uv = bin_dir / "uv"
    quoted = " ".join(f'"{part.replace(os.sep, "/")}"' for part in command)
    uv.write_text(f'#!/bin/sh\nshift 2\nexec {quoted} "$@"\n')
    uv.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k != "WORK_FLOW_LIB"}
    env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    return env


@pytest.mark.skipif(
    not (shutil.which("git") and shutil.which("make") and os.name == "posix"),
    reason="needs git, make and a POSIX shell",
)
def test_scaffold_stamps_the_runtime_with_the_hash_of_the_plugins_lib(scaffolded: Path) -> None:
    plugin_runtime = LocalFilesystem().read_tree(str(ROOT / "plugins" / "work-flow" / "lib"), "work_flow")

    assert (scaffolded / STAMP_PATH).read_text(encoding="utf-8") == runtime_stamp(plugin_runtime) + "\n"


@pytest.mark.skipif(
    not (shutil.which("git") and shutil.which("make") and os.name == "posix"),
    reason="needs git, make and a POSIX shell (make on Windows finds the real uv.exe, not the fake)",
)
def test_a_fresh_clone_of_a_scaffolded_project_passes_backlog_lint(scaffolded: Path, tmp_path: Path) -> None:
    clone = tmp_path / "clone"
    git(scaffolded, "add", "-A")
    git(scaffolded, "commit", "-q", "-m", "scaffold")
    subprocess.run(["git", "clone", "-q", str(scaffolded), str(clone)], check=True)  # noqa: S603, S607
    # `uv run python X` runs X with this Python.
    env = fake_uv(tmp_path / "bin", sys.executable, "-I", "-S")

    result = subprocess.run(  # noqa: S603
        ["make", "-C", str(clone), "backlog-lint"],  # noqa: S607
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def make_arch(project: Path, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    """Runs the scaffolded `make arch` offline, with this repository's own import-linter."""
    lint_imports = shutil.which("lint-imports")
    assert lint_imports is not None
    # `uv run lint-imports` runs this lint-imports; PYTHONPATH stands in for installing p.
    env = fake_uv(tmp_path / "bin", lint_imports)
    env["PYTHONPATH"] = str(project / "src")
    return subprocess.run(  # noqa: S603
        ["make", "-C", str(project), "arch"],  # noqa: S607
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


@pytest.mark.skipif(
    not (shutil.which("lint-imports") and shutil.which("make") and os.name == "posix"),
    reason="needs import-linter (a dev dependency), make and a POSIX shell",
)
@pytest.mark.parametrize("module", ["os", "random"])
def test_lint_imports_fails_when_the_scaffolded_domain_imports(module: str, scaffolded: Path, tmp_path: Path) -> None:
    (scaffolded / "src" / "p" / "domain" / "impure.py").write_text(f"import {module}\n")

    result = make_arch(scaffolded, tmp_path)

    assert result.returncode != 0
    assert f"p.domain.impure -> {module}" in result.stdout


@pytest.mark.skipif(
    not (shutil.which("lint-imports") and shutil.which("make") and os.name == "posix"),
    reason="needs import-linter (a dev dependency), make and a POSIX shell",
)
def test_lint_imports_passes_on_a_fresh_scaffolded_project(scaffolded: Path, tmp_path: Path) -> None:
    result = make_arch(scaffolded, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def bitbucket_script() -> list[str]:
    document = yaml.safe_load((SETUP / "ci" / "bitbucket" / "bitbucket-pipelines.yml").read_text())
    [group] = document["pipelines"]["pull-requests"]["**"]
    steps = [s["step"] for s in group["parallel"]]
    [pull_request] = [s for s in steps if s["name"] == "Pull request checks"]
    script: list[str] = pull_request["script"]
    return script


def test_bitbucket_snippet_runs_diff_cover_size_warning_and_decision_check() -> None:
    script = "\n".join(bitbucket_script())

    assert "diff-cover coverage.xml" in script
    assert "--cov-branch" in script
    assert "scripts/decision_check.py" in script


def test_bitbucket_pr_size_warning_defaults_to_400_and_never_fails(tmp_path: Path) -> None:
    [size] = [line for line in bitbucket_script() if "PR_SIZE_WARN_LINES" in line]
    repo = tmp_path / "repo"
    repo.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo)]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)  # noqa: S603
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "base"], check=True)  # noqa: S603
    (repo / "a.txt").write_text("x\n" * 401)
    subprocess.run([*git, "add", "-A"], check=True)  # noqa: S603
    subprocess.run([*git, "commit", "-q", "-m", "big"], check=True)  # noqa: S603
    bash = shutil.which("bash")
    assert bash is not None

    def run(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(  # noqa: S603 - fixed command in a test
            [bash, "-c", f"BASE=HEAD~1; {size}"],
            capture_output=True,
            text=True,
            cwd=repo,
            env={**os.environ, **env},
            check=False,
        )

    warned = run({})
    assert warned.returncode == 0
    assert "changes 401 lines (over 400)" in warned.stdout
    assert run({"PR_SIZE_WARN_LINES": "500"}).stdout == ""


def test_decision_check_template_flags_a_new_dependency(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    shutil.copy(TEMPLATES / "scripts" / "decision_check.py", repo / "scripts")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo)]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)  # noqa: S603
    subprocess.run([*git, "add", "-A"], check=True)  # noqa: S603
    subprocess.run([*git, "commit", "-q", "-m", "base"], check=True)  # noqa: S603
    subprocess.run([*git, "switch", "-q", "-c", "work"], check=True)  # noqa: S603
    (repo / "pyproject.toml").write_text('[project]\ndependencies = ["httpx"]\n')
    subprocess.run([*git, "add", "-A"], check=True)  # noqa: S603
    subprocess.run([*git, "commit", "-q", "-m", "Add httpx"], check=True)  # noqa: S603
    script = repo / "scripts" / "decision_check.py"

    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, "-I", "-S", str(script), "--base", "main"],
        capture_output=True,
        text=True,
        env={**os.environ, "WORK_FLOW_LIB": str(LIB)},
        check=False,
    )

    assert result.returncode == 1
    assert "pyproject.toml (dependencies or import contracts) changed" in result.stderr


def run_type_guard(repo: Path, env: dict[str, str], *flags: str) -> subprocess.CompletedProcess[str]:
    """Run the template's script in ``repo`` as if locally, with ``env`` added."""
    script = repo / "scripts" / "type_guard.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(TEMPLATES / "scripts" / "type_guard.py", script)
    clean = {k: v for k, v in os.environ.items() if k not in ("CI", "WORK_FLOW_LIB")}
    return subprocess.run(  # noqa: S603 - fixed command in a test
        [sys.executable, *flags, str(script), "--base", "nope"],
        capture_output=True,
        text=True,
        env=clean | env,
        check=False,
    )


def test_type_guard_template_without_work_flow_exits_2(tmp_path: Path) -> None:
    result = run_type_guard(tmp_path, {}, "-I", "-S")

    assert result.returncode == 2
    assert "WORK_FLOW_LIB" in result.stderr
    assert "Traceback" not in result.stderr


def test_type_guard_template_passes_outside_a_git_repository(tmp_path: Path) -> None:
    result = run_type_guard(tmp_path, {"WORK_FLOW_LIB": str(LIB), "GIT_CEILING_DIRECTORIES": str(tmp_path.parent)})

    assert result.returncode == 0, result.stderr
    assert "no remote yet" in result.stderr


@pytest.mark.parametrize("setting", [None, "nowhere"])
def test_type_guard_template_finds_the_copy_in_the_repository_first(setting: str | None, tmp_path: Path) -> None:
    shutil.copytree(LIB, tmp_path / ".claude" / "work-flow" / "lib")
    other = tmp_path / "installed" / "work_flow"
    other.mkdir(parents=True)
    (other / "__init__.py").write_text("raise RuntimeError('the wrong copy')\n")
    env = {"CI": "true", "PYTHONPATH": str(other.parent)} | ({"WORK_FLOW_LIB": setting} if setting else {})

    result = run_type_guard(tmp_path, env)

    assert result.returncode == 2
    assert "type guard: cannot compare" in result.stderr


def test_type_guard_template_flags_a_new_ignore_and_needs_a_remote_only_in_ci(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    shutil.copy(TEMPLATES / "scripts" / "type_guard.py", repo / "scripts")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    git(repo, "switch", "-q", "-c", "work")
    (repo / "a.py").write_text("x = 1  # type: ignore\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "ignore")
    env = {k: v for k, v in os.environ.items() if k != "CI"} | {"WORK_FLOW_LIB": str(LIB)}

    def run(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, "-I", "-S", str(repo / "scripts" / "type_guard.py"), "--base", "main"]
        return subprocess.run(command, capture_output=True, text=True, env=env, check=False)  # noqa: S603

    assert run(env).returncode == 0
    in_ci = run(env | {"CI": "true"})
    assert in_ci.returncode == 1
    assert "a.py: ignore added" in in_ci.stderr


def test_bitbucket_checks_step_runs_every_make_check_target() -> None:
    document = yaml.safe_load((SETUP / "ci" / "bitbucket" / "bitbucket-pipelines.yml").read_text())
    [checks, _integration] = [s["step"] for s in document["pipelines"]["default"][0]["parallel"]]
    makefile = (TEMPLATES / "Makefile").read_text()
    [check_line] = [line for line in makefile.splitlines() if line.startswith("check:")]

    assert [f"make {t}" for t in check_line.split()[1:]] == [
        line for line in checks["script"] if line.startswith("make ")
    ]


def test_github_ci_runs_every_make_check_target() -> None:
    workflow = yaml.safe_load((SETUP / "ci/github/.github/workflows/ci.yml").read_text())
    runs = [step.get("run") for step in workflow["jobs"]["checks"]["steps"]]
    makefile = (TEMPLATES / "Makefile").read_text()
    [check_line] = [line for line in makefile.splitlines() if line.startswith("check:")]

    assert [f"make {t}" for t in check_line.split()[1:]] == [r for r in runs if r and r.startswith("make ")]


SEMGREP_WRAPPER = TEMPLATES / "scripts" / "semgrep.sh"


def semgrep_calls() -> list[str]:
    """Semgrep commands in the templates' Makefile and pre-commit hooks and in this Makefile."""
    hooks = yaml.safe_load((TEMPLATES / ".pre-commit-config.yaml").read_text())
    entries = [h["entry"] for repo in hooks["repos"] for h in repo["hooks"] if "entry" in h]
    recipes = [
        line.strip()
        for makefile in (TEMPLATES / "Makefile", ROOT / "Makefile")
        for line in makefile.read_text().splitlines()
        if line.startswith("\t")
    ]
    return [c for c in entries + recipes if "semgrep" in c.split()[0] or " semgrep " in c]


def test_every_semgrep_call_goes_through_the_wrapper_with_no_network() -> None:
    calls = semgrep_calls()

    # Two in the templates' Makefile, the pre-commit hook, and this repository's fixture test
    # and scan of src/.
    assert len(calls) == 5, calls
    for call in calls:
        wrapper, *args = call.split()
        assert wrapper.endswith("scripts/semgrep.sh"), call
        if args[0] == "test":
            # osemgrep's test runner: no semgrep.dev, no Python multiprocessing forkserver.
            continue
        assert "--test" not in args, call
        assert {"--metrics=off", "--disable-version-check"} <= set(args), call


def test_semgrep_wrapper_keeps_semgrep_state_in_a_temp_folder(tmp_path: Path) -> None:
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    seen = tmp_path / "seen"
    names = "XDG_CONFIG_HOME SEMGREP_SETTINGS_FILE SEMGREP_LOG_FILE SEMGREP_VERSION_CACHE_PATH"
    fake_uv = fake_bin / "uv"
    # Git Bash's own paths (/tmp/...) mean nothing to Python on Windows: cygpath translates them.
    fake_uv.write_text(
        "#!/usr/bin/env bash\n"
        'native() { if command -v cygpath > /dev/null; then cygpath -m "$1"; else echo "$1"; fi; }\n'
        f'{{ echo "$*"; for n in {names}; do native "${{!n}}"; done; '
        f'[ -d "$XDG_CONFIG_HOME" ] && echo exists; }} > "{seen.as_posix()}"\n'
        "exit 3\n"
    )
    fake_uv.chmod(0o755)

    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [find_bash(), str(SEMGREP_WRAPPER), "test", "--quiet", "semgrep"],
        capture_output=True,
        text=True,
        env={**os.environ, "PATH": f"{fake_bin}{os.pathsep}{os.environ['PATH']}"},
        check=False,
    )

    assert result.returncode == 3
    args, config, settings, log, version, exists = seen.read_text().splitlines()
    assert args == "run semgrep test --quiet semgrep"
    assert exists == "exists"
    assert Path(config).is_absolute()
    if os.name == "posix":  # Windows keeps its temp folder under the home folder
        assert not Path(config).is_relative_to(Path.home())
    assert {Path(p).parent for p in (settings, log, version)} == {Path(config)}
    assert not Path(config).exists(), "the wrapper removes its temp folder"


def test_semgrep_wrapper_passes_shellcheck() -> None:
    shellcheck = shutil.which("shellcheck")
    assert shellcheck is not None, "shellcheck-py is a dev dependency"

    result = subprocess.run(  # noqa: S603 - fixed command in a test
        [shellcheck, str(SEMGREP_WRAPPER)], capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("hook", ["trailing-whitespace", "end-of-file-fixer"])
def test_whitespace_hooks_skip_the_sandbox_protected_claude_files(hook: str) -> None:
    config = yaml.safe_load((TEMPLATES / ".pre-commit-config.yaml").read_text())
    [exclude] = [h["exclude"] for r in config["repos"] for h in r["hooks"] if h["id"] == hook]

    for path in (".mcp.json", ".claude/settings.json", ".claude/rules/tests.md", "backlog/x.md"):
        assert re.search(exclude, path), path
    for path in ("README.md", "src/pkg/a.py", "x.mcp.json", "docs/.claude.md"):
        assert not re.search(exclude, path), path


def test_semgrep_hook_skips_the_vendored_work_flow_copy() -> None:
    config = yaml.safe_load((TEMPLATES / ".pre-commit-config.yaml").read_text())
    [exclude] = [h["exclude"] for r in config["repos"] for h in r["hooks"] if h["id"] == "semgrep"]

    for path in (".claude/work-flow/lib/work_flow/domain/sync.py", "semgrep/work-flow.py"):
        assert re.search(exclude, path), path
    for path in ("src/pkg/a.py", "tests/test_a.py", "src/pkg/.claude/work-flow/a.py"):
        assert not re.search(exclude, path), path


def test_claude_md_template_lists_what_needs_the_sandbox_off() -> None:
    text = (TEMPLATES / "CLAUDE.md").read_text()
    section = text.split("## Sandbox\n", 1)[1].split("\n## ", 1)[0]

    for needs_it_off in ("make setup", "pre-commit install", "git commit", ".mcp.json"):
        assert needs_it_off in section, needs_it_off


def semgrepignore_entries() -> list[str]:
    lines = (TEMPLATES / "semgrepignore").read_text().splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def test_semgrepignore_replaces_the_defaults_without_skipping_tests() -> None:
    entries = semgrepignore_entries()

    assert not any(e.strip("/").startswith("tests") for e in entries), entries
    # semgrep's defaults for large and generated folders, then work-flow's own non-code folders.
    defaults = {".git/", ".venv/", ".env/", ".tox/", ".semgrep/", "node_modules/", "vendor/"}
    assert defaults | {"build/", "dist/"} | {".claude/", "backlog/", "docs/"} <= set(entries)


@pytest.mark.skipif(
    not (shutil.which("semgrep") and shutil.which("git") and shutil.which("bash")),
    reason="needs semgrep (a dev dependency), git and bash",
)
def test_semgrep_on_a_scaffolded_project_flags_a_violation_in_tests(scaffolded: Path, tmp_path: Path) -> None:
    (scaffolded / "tests" / "test_x.py").write_text(
        "from unittest import mock\n\nfrom p import wiring\n\n\n"
        "def test_x():\n"
        '    with mock.patch.object(wiring, "main"):\n'
        "        wiring.main()\n"
    )
    # In a git repository semgrep scans the files git knows, minus .semgrepignore or its defaults.
    git(scaffolded, "add", "-A")
    semgrep = shutil.which("semgrep")
    assert semgrep is not None
    # `uv run semgrep X` runs this semgrep on X.
    env = fake_uv(tmp_path / "bin", semgrep)
    makefile = (scaffolded / "Makefile").read_text().splitlines()
    scan = makefile[makefile.index("semgrep:") + 1].split()

    result = subprocess.run(  # noqa: S603 - the scaffolded Makefile's own scan
        [find_bash(), *scan, "--json"],
        capture_output=True,
        text=True,
        cwd=scaffolded,
        env=env,
        check=False,
    )

    assert result.returncode == 1, result.stderr
    findings = json.loads(result.stdout)["results"]
    assert [(Path(f["path"]).as_posix(), f["check_id"].rsplit(".", 1)[-1]) for f in findings] == [
        ("tests/test_x.py", "work-flow-mock-unit-under-test")
    ]
